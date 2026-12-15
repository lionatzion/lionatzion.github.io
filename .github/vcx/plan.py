"""Choose one session for the entire run, before installing or contacting sources."""
import os
import refresh as r


def plan(now, state, force=False):
    day = r.target(now, manual=force)
    if day is None:
        return 'holiday', ''
    session = day.isoformat()
    r.check(state['session'] <= session, 'Refusing to regress the published session')
    complete = state.get('completed') == state['session'] == session
    return ('verify' if complete and not force else 'refresh'), session


if __name__ == '__main__':
    now = r.dt.datetime.now(r.NY)
    event = os.environ['GITHUB_EVENT_NAME']
    force = event == 'workflow_dispatch' and os.getenv('VCX_RECOVERY') != 'true'
    state = r.json.loads(r.PAT.search(r.APP.read_text())[0])
    action, session = plan(now, state, force)
    message = (f"VCX {event} at {now.isoformat(timespec='minutes')} · {action} "
               f"· target {session or 'closed'} · stored {state['session']} "
               f"· completed {state.get('completed', 'pending')}")
    print(message)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
        print(message, file=summary)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print(f'action={action}', file=output)
        print(f'session={session}', file=output)
