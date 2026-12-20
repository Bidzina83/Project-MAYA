"""Windows owned-process lifecycle for the synthetic snapshot host profile."""
from dataclasses import dataclass
import subprocess
import time


@dataclass(frozen=True)
class StopObservation:
    process_id: int
    exit_code: int | None
    deadline_expired: bool
    forced: bool
    cleanup_unresolved: bool


def supervise(argv, *, cwd, env, deadline, request_stop, cancelled=None, interactive=False):
    """Supervise a suspended-created, job-assigned command by its exact handle.

    Import Windows bindings only at execution; missing bindings fail before
    creating a child. This is lifecycle ownership, not security isolation.
    """
    import win32api
    import win32con
    import win32event
    import win32job
    import win32process

    job=win32job.CreateJobObject(None,None)
    limits=win32job.QueryInformationJobObject(job,win32job.JobObjectExtendedLimitInformation)
    limits['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    win32job.SetInformationJobObject(job,win32job.JobObjectExtendedLimitInformation,limits)
    process=thread=None
    assigned=False
    try:
        flags=win32con.CREATE_SUSPENDED
        if not interactive: flags|=win32con.CREATE_NO_WINDOW
        process,thread,pid,_=win32process.CreateProcess(str(argv[0]),subprocess.list2cmdline(list(map(str,argv))),
            None,None,False,flags,env,str(cwd),win32process.STARTUPINFO())
        try:
            win32job.AssignProcessToJobObject(job,process)
            assigned=True
            win32process.ResumeThread(thread)
        except Exception:
            win32api.TerminateProcess(process,2)
            win32event.WaitForSingleObject(process,10000)
            raise
        while True:
            left=max(0,int((deadline-time.monotonic())*1000))
            result=win32event.WaitForSingleObject(process,min(left,50))
            if result!=win32event.WAIT_TIMEOUT or not left or (cancelled is not None and cancelled.is_set()): break
        expired=result==win32event.WAIT_TIMEOUT and time.monotonic()>=deadline-.001
        forced=False
        if result==win32event.WAIT_TIMEOUT:
            request_stop()
            if win32event.WaitForSingleObject(process,2000)==win32event.WAIT_TIMEOUT:
                forced=True
                win32job.TerminateJobObject(job,2)
        observed=win32event.WaitForSingleObject(process,10000)==win32event.WAIT_OBJECT_0
        accounting=win32job.QueryInformationJobObject(job,win32job.JobObjectBasicAccountingInformation)
        if accounting['ActiveProcesses']:
            forced=True
            win32job.TerminateJobObject(job,2)
            end=time.monotonic()+10
            while accounting['ActiveProcesses'] and time.monotonic()<end:
                time.sleep(.02)
                accounting=win32job.QueryInformationJobObject(job,win32job.JobObjectBasicAccountingInformation)
        return StopObservation(pid,win32process.GetExitCodeProcess(process) if observed else None,
                               expired,forced,not observed or bool(accounting['ActiveProcesses']))
    finally:
        if process is not None and not assigned:
            win32api.TerminateProcess(process,2)
        if thread is not None: thread.Close()
        if process is not None: process.Close()
        job.Close()
