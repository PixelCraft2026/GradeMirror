param([string]$Source,[string]$Reference,[string]$Project,[ValidateSet('fast','fine','both')][string]$Mode='both',[string]$AppDirectory=$PSScriptRoot)
# Runs locally. Never uploads anything. Only share receipt.json after reading it.
$ErrorActionPreference='Stop'
$exe=(Resolve-Path -LiteralPath (Join-Path $AppDirectory 'GradeMirror-CLI.exe')).Path
if ($Project) {$Project=(Resolve-Path -LiteralPath $Project).Path}
if ($Source) {$Source=(Resolve-Path -LiteralPath $Source).Path}
if ($Reference) {$Reference=(Resolve-Path -LiteralPath $Reference).Path}
$previousLocal=$env:LOCALAPPDATA
$previousRoaming=$env:APPDATA
$previousCodec=[Console]::OutputEncoding
[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false)
$work=Join-Path $env:LOCALAPPDATA ('GradeMirror-Test\'+[Guid]::NewGuid().ToString('N').Substring(0,10))
New-Item -ItemType Directory -Path $work | Out-Null
$env:LOCALAPPDATA=$work
$env:APPDATA=$work
$receipt=[ordered]@{version='0.1.2';status='INCOMPLETE';tests=@()}
$save=Join-Path $work 'receipt.json'
$step='doctor'
function Invoke-GradeMirrorCheck([string[]]$Arguments){
    $raw=& $exe @Arguments --json 2>> (Join-Path $work 'private.log')
    $exit=$LASTEXITCODE
    $item=($raw -join " ") | ConvertFrom-Json
    if ($exit -ne 0) {
        if ($item.code -cmatch '^[A-Z][A-Z0-9_]{1,80}$') {$receipt['code']=$item.code}
        throw "GradeMirror refused $step (exit $exit)"
    }
    return $item
}
function Read-GradeMirrorFile([string]$Caption){
    Add-Type -AssemblyName System.Windows.Forms
    $picker=New-Object System.Windows.Forms.OpenFileDialog
    $picker.Title=$Caption
    if ($picker.ShowDialog() -ne 'OK') {throw 'No input selected'}
    return $picker.FileName
}
try {
    $doctor=Invoke-GradeMirrorCheck @('doctor')
    if ($doctor.version -ne '0.1.2' -or $doctor.edition -ne 'gpu') {throw 'Expected 0.1.2 GPU'}
    if ($doctor.channel -notin @('Standard','Compatibility')) {throw 'Unexpected channel'}
    $receipt['channel']=$doctor.channel
    $receipt['windows']=$doctor.windows_build
    if ($doctor.device_detection.state -cnotmatch '^[A-Z_]{2,60}$') {throw 'Unexpected GPU status'}
    $receipt['detection']=$doctor.device_detection.state
    if ($doctor.device_detection.state -ne 'NVIDIA_DEVICE_SELECTED') {throw 'No supported GPU'}
    if (!$Project) {
        if (!$Source) {$Source=Read-GradeMirrorFile 'Choose source'}
        if (!$Reference) {$Reference=Read-GradeMirrorFile 'Choose same-scene reference'}
    }
    $modes=if ($Project) {'existing'} elseif ($Mode -eq 'both') {'fast','fine'} else {$Mode}
    foreach ($m in $modes) {
        $dst=Join-Path $work "$m.grademirror"
        if ($Project) {
            $step='copy'
            if (!(Test-Path -LiteralPath (Join-Path $Project 'project.json'))) {throw 'Select an existing project directory'}
            Copy-Item -LiteralPath $Project -Destination $dst -Recurse
            $ops=@('replay')
        } else {
            $step="create-$m"
            $null=Invoke-GradeMirrorCheck @('project','create','--source',$Source,'--reference',$Reference,'--out',$dst,'--mode',$m)
            $ops=@('fit','replay')
        }
        $first=$null
        foreach ($op in $ops) {
            $step="$m-$op"
            Write-Host $step
            $file=Join-Path $work "$step.jpg"
            $timer=[Diagnostics.Stopwatch]::StartNew()
            $result=Invoke-GradeMirrorCheck @($op,'--project',$dst,'--backend','gpu','--export',$file,'--export-format','jpeg','--dynamic-range','sdr','--jpeg-quality','95','--alpha','0.72')
            if ($result.operation.light_backend -ne 'gpu' -or $result.operation.state -ne 'SUCCEEDED' -or !$result.release.released -or !(Test-Path -LiteralPath $file)) {throw 'GPU route or export missing'}
            $hash=$result.export.metadata.pixels_sha256
            if ($hash -cnotmatch '^[a-f0-9]{64}$' -or ($first -and $hash -ne $first)) {throw 'Pixel mismatch'}
            $first=$hash
            $plan=Get-ChildItem -LiteralPath (Join-Path $work 'GradeMirror\012') -Recurse -Filter '*.json' | Where-Object {$_.Directory.Name -eq 'plans'} | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
            if (!$plan) {throw 'No stage plan found'}
            $data=Get-Content -LiteralPath $plan.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
            $dev=$data.device
            $expected=if ($doctor.channel -eq 'Standard') {'cu130'} else {'cu124'}
            if ($data.numeric_profile -ne $expected -or $data.operation -ne $op -or !$result.request_key) {throw 'Worker or operation mismatch'}
            $record=Get-Content -LiteralPath $result.operation.receipt_path -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($record.gpu.name -ne $dev.name -or $record.gpu.driver_version -ne $dev.driver_version -or $record.gpu.torch -cnotmatch ('^[0-9.]+\+'+$expected+'$')) {throw 'GPU execution receipt mismatch'}
            if ($data.selection.backend -ne 'gpu' -or $data.request_key -ne $result.request_key -or $dev.name -notmatch '^[A-Za-z0-9 ()._-]{1,90}$' -or $dev.driver_version -notmatch '^\d+\.\d+$') {throw 'GPU plan not confirmed'}
            $receipt.tests+=@([ordered]@{mode=$m;operation=$op;backend='gpu';profile=$expected;torch=$record.gpu.torch;model=$dev.name;driver=$dev.driver_version;seconds=[math]::Round($timer.Elapsed.TotalSeconds,1);exported=$true;released=$true})
        }
    }
    $receipt.status='PASS'
} finally {
    $env:LOCALAPPDATA=$previousLocal
    $env:APPDATA=$previousRoaming
    [Console]::OutputEncoding=$previousCodec
    $receipt['lastStep']=$step
    $receipt | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $save -Encoding UTF8
    Write-Host "Review and share only $save"
}

