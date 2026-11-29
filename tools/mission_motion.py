"""Literal Mission6 motion arithmetic; no raster or host callback assumptions."""


def signed16(value):
    return ((value+32768)&65535)-32768


def trunc_div(numerator, denominator):
    return (-1 if (numerator<0)!=(denominator<0) else 1)*(abs(numerator)//abs(denominator))


def distance(a, b):
    """27:004d sums signed16 coordinate differences as an unsigned word."""
    return sum(abs(signed16(y-x)) for x,y in zip(a,b))&65535


def interpolate(a, b, fraction):
    """27:04b4: ushort fraction/65535, signed division towards zero."""
    return [signed16(x+trunc_div(signed16(y-x)*fraction,65535)) for x,y in zip(a,b)]


def create_motion(bounds, draw, now=0):
    """6:0099 consumes four independent points (eight source random draws)."""
    if len(bounds)!=4 or any(not isinstance(v,int) or not -32768<=v<=32767 for v in bounds):
        raise ValueError('Expected four signed16-bit bounds')
    if not 0<=bounds[2]-bounds[0]<=32767 or not 0<=bounds[3]-bounds[1]<=32767:
        raise ValueError('Expected nonnegative signed16-bit motion area')
    def point():
        return [bounds[i]+draw()*(bounds[i+2]-bounds[i])//32768 for i in [0,1]]
    start,target,filtered,follow=[point() for _ in range(4)]
    return dict(bounds=list(bounds),start=start,target=target,raw=start.copy(),
                filter=filtered,follow=follow,duration=distance(start,target)*1000>>7,
                startTime=now,stopped=False,fast=False)


def set_fast(state):
    """6:04a2 changes travel speed and exposes raw, rather than followed, position."""
    state['fast']=True
    state['duration']=distance(state['start'],state['target'])*1000>>6


def tick_motion(state, now, draw):
    """6:01b4 makes one update; filters deliberately have no time-based catchup."""
    elapsed=(now-state['startTime'])&0xffffffff
    if elapsed<state['duration']:
        state['raw']=interpolate(state['start'],state['target'],elapsed*65535//state['duration'])
    elif state['stopped']:
        state['raw']=state['target'].copy()
    else:
        state['start']=state['target'].copy();state['raw']=state['target'].copy()
        bounds=state['bounds']
        state['target']=[bounds[i]+draw()*(bounds[i+2]-bounds[i])//32768 for i in [0,1]]
        state['duration']=distance(state['start'],state['target'])*1000>>(6 if state['fast'] else 7)
        state['startTime']=now
    state['filter']=interpolate(state['filter'],state['raw'],0x3000)
    delta=distance(state['filter'],state['follow'])
    if delta:
        fraction=min((0x7fff8//delta)&65535,0x1800)
        state['follow']=interpolate(state['follow'],state['filter'],fraction)
    return state['raw'] if state['fast'] else state['follow']
