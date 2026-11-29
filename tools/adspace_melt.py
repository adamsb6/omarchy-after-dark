"""Reuse qualified shared Melt brush data with Space18's original parameters."""
from mission_gdi import brushes


def attach_space_melt(manifest):
    manifest['spaceSource']['ships']['melt'] = dict(resolution=16,minimumChange=256,
        librarySeed=1,brushes=brushes(),size=[112,95],speed=2,amplitudeRange=[80,119],span=128,
        levelPerMillisecond=8,
        source='SPACE18:037f minimumChange;0348 resolution;05bc Time;07cd Spawn;17 path; AD_MOD46 shared materialization shader.',
        qualifications=[
            'Shared native monochrome brush data retain the reported one-pixel RGB128 checker-phase exception in seven of fifty whole-mask comparisons; no universal Windows driver identity is claimed.',
            'Original DLL RNG is independent of Space1 and Space14. Literal library seed1 is retained; prior whole-module library consumption and native wall-clock cadence are not claimed.',
            'Original shader explicitly zeros color beneath its final white mask, so binary alpha is equivalent here. Ordinary indexed sprites still require separate AND/OR planes.'])
