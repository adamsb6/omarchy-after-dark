#!/usr/bin/env python3
"""Generate bounded original Horta chooser/clearance cases, without native APIs."""
import argparse
import json
from pathlib import Path
from horta_controller_oracle import build_oracle


def expand(spec):
    return spec | dict(path=[[spec.get('x', -30) + i, spec.get('y', 200)] for i in range(spec.get('length', 200))])


def fixture(source):
    profiles = [
        [dict(type=0)], [dict(type=1)], [dict(type=2)],
        [dict(type=0, active=1)],
        [dict(type=0), dict(type=0, x=100, length=120)],
        [dict(type=2), dict(type=1), dict(type=0, visits=1)],
        [dict(type=0, active=1), dict(type=0, active=2), dict(type=1)],
        [dict(type=1, x=0, length=641)],
        [dict(type=1, x=-1, length=643)],
        [dict(type=1, visits=1, x=-1, length=643)],
    ]
    rows = []
    engines = {width: build_oracle(source, width, 480) for width in [320, 640, 800]}
    for width, engine in engines.items():
        for profile, paths in enumerate(profiles):
            previous_values = [-1, 0] if len(paths) == 1 else [-1, 0, len(paths) - 1]
            for previous in previous_values:
                for seed in [0, 1, 42, 1234, 65535, 0xffffffff]:
                    state = dict(seed=seed, previous=previous, clear=bool(seed & 1))
                    rows.append(dict(width=width, profile=profile, input=state, output=engine.choose([expand(p) for p in paths], **state)))
    for profile in [1, 7, 8, 9]:
        paths = profiles[profile]
        for reverse in [0, 1]:
            for cursor in [0, 1, 64, 65, 66, 100, 135, 136, 199, 200, 578, 579, 642]:
                for seed in [1, 42, 1234]:
                    state = dict(seed=seed, previous=-1, clear=True,
                                 redshirts=[dict(path=0, state=1, cursor=cursor, reverse=reverse),
                                            dict(path=0, state=0, cursor=0, reverse=1-reverse)])
                    rows.append(dict(width=640, profile=profile, input=state, output=engines[640].choose([expand(p) for p in paths], **state)))
    return dict(routines=['HORTA3:03ff', 'HORTA7:19ba', 'HORTA6:155a/164b'],
                sourceSha256='f30e779b6eec06c14dbadfcb73e7d0dbc9b220ab6280de5fa6de54af111abbeb',
                contracts=['Actual original chooser, PRNG, path coordinate lookup and ten-redshirt clearance instructions execute in private bounded memory.',
                           'Image bounds use original frame0 dimensions30x30; timer returns1000. Native raster, whole-module callback order and redshirt updates are separate qualifications.'],
                profiles=profiles, rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(fixture(args.source), separators=(',', ':')) + '\n')
