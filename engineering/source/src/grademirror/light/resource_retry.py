"""An explicit second attempt after a proved pre-science resource refusal."""
import time
from pathlib import Path

from ..common import GMError, atomic_json, strict_load
from ..cpu_replay.contract import need


RECEIPT = "light-resource-refusal.json"
CLAIM = "light-resource-retry.json"


def pre_probe(facts, ram_floor, commit_floor, active, work, *, locked, sampled_at, sampled_monotonic):
    ram=facts["physical"]["available_bytes"]
    commit=facts["commit"]["headroom_bytes"]
    if type(ram) is int and type(commit) is int and ram>=ram_floor and commit>=commit_floor:
        return
    error=InnerResource("PREVIEW_PROBE_MEMORY_NOT_READY","读取照片前的内存或提交余量未达要求。",
                        "pre_probe",[("ram",ram,ram_floor),("commit",commit,commit_floor)],
                        reason="RESOURCE_UNKNOWN" if type(ram) is not int or type(commit) is not int else "CAPACITY_CHANGED")
    proof=error.inner_resource
    proof.update(sampled_at=sampled_at,sampled_monotonic=sampled_monotonic,decision_monotonic=time.monotonic(),
                 cpu_key=work.name,request_key=active["request_key"],project=active["project"],
                 plan_id=active["plan_id"],intent=intent(active),operation=active["operation"],
                 qualification=bool(active.get("validation_evidence")),pool_token=None)
    missing=False
    if locked:
        try:
            work.lstat()
        except FileNotFoundError:
            missing=True
        except OSError:
            pass
    if missing:
        proof.update(science="NOT_STARTED",cleanup="COMPLETE",attempt_id=None,job_id=None,
                     lifecycle=dict(terminal="NOT_CREATED",probe="NOT_CREATED",owner="NOT_CREATED",
                                    reservation="NOT_CREATED",pool="NOT_CLAIMED",lease="NOT_CREATED",wait=None))
    path=Path(active["store"])/f"pre-probe-{work.name}.json"
    proof["evidence"]=str(path)
    atomic_json(path,proof)
    raise error


class ResourceChoice(GMError):
    def __init__(self, receipt):
        routing=receipt.get("routing")
        code="NEEDS_RESOURCE_CHOICE" if routing is not None else receipt["inner_resource"]["code"]
        super().__init__(code,receipt["message"],5)
        self.inner_resource=receipt["inner_resource"]
        if "failure" in receipt:
            self.diagnostics = receipt["failure"]
        if routing is not None:
            self.routing=routing


class InnerResource(GMError):
    def __init__(self, code, message, stage, samples, *, reason="CAPACITY_CHANGED"):
        super().__init__(code, message, 5)
        self.inner_resource = dict(code=code, stage=stage, sampled_at=time.time(), reason=reason,
                                   shortages=[dict(stage=stage, resource=resource, available=available,
                                                   required=required, gap=max(0, required-available)
                                                   if type(available) is int else None)
                                              for resource, available, required in samples],
                                   science="UNKNOWN", cleanup="UNKNOWN")

    def stopped(self, path, spec, **lifecycle):
        self.inner_resource.update(science="NOT_STARTED", cleanup="COMPLETE", operation_path=str(path),
                                   job_id=spec["job_id"], attempt_id=spec["attempt_id"], lifecycle=lifecycle)


def cpu_stopped(error, path, spec, process, state):
    """The synchronous admission branch is before reserve, pool claim and owner launch."""
    if not isinstance(error, InnerResource) or error.inner_resource["stage"] != "cpu_inner_admission":
        return
    startup = strict_load(path/"startup.json")
    if (process is None and startup["phase"]=="NOT_STARTED" and not startup.get("pool_token")
            and state["state"]=="FAILED" and state["cleanup"]==dict(complete=True,no_reservation_created=True)
            and not (path/"scientific-reservation.json").exists()
            and not (path/"session/owner-launch.json").exists()
            and not (path/"session/compute-go.json").exists()):
        error.stopped(path,spec,owner_created=False,tree_empty=True,lease_created=False,
                      pool="NOT_CLAIMED",terminal=state["state"])


def gpu_stopped(error, path, spec, session, owner, host, released, state):
    """Called only after terminal transition and normal claim/lock unwinding."""
    if (isinstance(error, InnerResource) and session is None and owner is None and host is None
            and state["state"]=="FAILED" and (released is None or released["state"]=="FREE")
            and not (path/"session").exists() and not (path/"compute-result.json").exists()):
        error.stopped(path,spec,owner_created=False,tree_empty=True,lease_created=False,
                      pool="NOT_CLAIMED" if released is None else "FREE",
                      token=released["token"] if released else None,terminal=state["state"])


def intent(plan):
    return dict(build=plan["build"],source=plan["source"]["sha256"],reference=plan["reference"]["sha256"],
                quality=plan["quality"],operation=plan["operation"],producer=plan["producer"])


def gpu_module_stop(store, route):
    """Read only this request's pre-script refusal. No inference from error text."""
    from ..common import reject_reparse
    from ..gm004a_operations import OperationStore
    from . import portable
    if route["backend"] != "gpu" or not portable.enabled():
        return None
    attempt = OperationStore(store, read_only=True).lookup_request(route["key"], saved_only=True)
    if not attempt:
        return None
    path, spec = attempt

    def record(name):
        item = path / name
        reject_reparse(item)
        if item.is_file() and item.stat().st_size <= 128 * 1024:
            doc = strict_load(item)
            if isinstance(doc, dict):
                return doc
        return {}

    entry = record("light-entry-error.json")
    if (entry.get("code") != "LIGHT_DLL_TRUST_UNKNOWN" or entry.get("role") != "gpu"
            or entry.get("stage") != "numeric_startup" or entry.get("plan_id") != route["plan_id"]):
        return None
    cleanup = record("cleanup.json")
    worker = cleanup.get("worker")
    if (not isinstance(worker, dict) or Path(worker.get("image_path", "")) != portable.executable(portable.gpu_role())
            or any(type(entry.get(k)) is not int or entry[k] <= 0 or entry[k] != worker.get(k)
                   for k in ("pid", "creation_time"))):
        return None
    from ..desktop.support_log import _project
    detail = _project({k:entry[k] for k in ("code","role","stage","rejected_count","rejected_modules",
                                             "module_observations") if k in entry})
    status = record("status.json")
    settled = record("preview-failure-cleanup.json")
    closed = record("fit-claim-closed.json")
    clean = (spec["kind"] == route["operation"] == "fit"
             and spec["semantics"]["project_path"] == route["project"]
             and all(row.get(k) == spec[k] for row in (closed,status) for k in ("job_id","attempt_id"))
             and closed.get("intent_sha256") == spec["intent_sha256"]
             and status.get("state") == "FAILED" and status.get("error_code") == "COMPUTE_FAILED"
             and "result_lease" in status and status["result_lease"] is None
             and settled.get("primary_code") == "COMPUTE_FAILED" and settled.get("cleanup") == "SETTLED"
             and settled.get("reservation_state") == "FREE" and settled.get("diagnostics") == []
             and cleanup.get("actual_wait") is True and cleanup.get("owned_processes_exited") is True
             and cleanup.get("forced_termination") is False and cleanup.get("worker_exit_code") == 1
             and not any((path / name).exists() for name in
                         ("compute-result.json", "fit-identity.json", "fit-progress.jsonl", "phase.json"))
             and not (store / "light-cancel.json").exists())
    return detail, (dict(stage="numeric_startup", code=entry["code"], shortages=[],
                         job_id=spec["job_id"], attempt_id=spec["attempt_id"],
                         science="NOT_STARTED", cleanup="COMPLETE") if clean else None)


def prior_intent(path, root, store, key, project, operation, plan):
    prior = Path(path).resolve()
    need(prior.name==RECEIPT and prior.parent.is_relative_to(root/"jobs") and prior.parent!=store,
         "LIGHT_RETRY_SCOPE")
    previous = strict_load(prior.parent/"light-route.json")
    result = strict_load(prior)
    proof = result["inner_resource"]
    need("routing" in result and result["plan_id"]==previous["plan_id"] and result["intent"]==intent(plan)
         and previous["project"]==str(project) and previous["operation"]==operation and previous["key"]!=key
         and proof["science"]=="NOT_STARTED" and proof["cleanup"]=="COMPLETE"
         and not (prior.parent/"light-cancel.json").exists(), "LIGHT_RETRY_PREDECESSOR_UNPROVED")
    if proof["stage"]=="numeric_startup" or result["routing"]["reason"]=="GPU_MODULE_BLOCKED":
        fresh = gpu_module_stop(prior.parent, previous)
        need(fresh and fresh[1] and all(proof.get(k)==v for k,v in fresh[1].items())
             and result["routing"]["reason"]=="GPU_MODULE_BLOCKED"
             and result["routing"]["can_choose_cpu"] is True
             and plan["selection"]["backend"]=="cpu" and plan["operation"]=="fit"
             and plan["producer"] is None, "LIGHT_RETRY_GPU_STOP_UNPROVED")
    if proof["stage"]=="pre_probe":
        evidence=prior.parent/f"pre-probe-{previous['cpu_key']}.json"
        saved=strict_load(evidence)
        need(proof["attempt_id"] is None and proof["job_id"] is None and proof["evidence"]==str(evidence)
             and saved["plan_id"]==previous["plan_id"] and saved["request_key"]==previous["key"]
             and saved["intent"]==result["intent"] and saved["lifecycle"]==proof["lifecycle"]
             and saved["lifecycle"]["terminal"]=="NOT_CREATED" and saved["science"]=="NOT_STARTED"
             and saved["cleanup"]=="COMPLETE", "LIGHT_RETRY_PREPROBE_UNPROVED")
    claim = prior.parent/CLAIM
    need(not claim.exists(), "LIGHT_RETRY_ALREADY_USED")
    atomic_json(claim,dict(previous_key=previous["key"],next_key=key,next_store=str(store),at=time.time()))
    return dict(previous_store=str(prior.parent),previous_key=previous["key"],previous_attempt=proof["attempt_id"])
