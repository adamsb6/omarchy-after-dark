#!/usr/bin/env python3
"""Inspect and capture the isolated original-Windows QEMU reference machine.

QMP controls only the explicitly selected VM socket. Guest display captures do
not access the host desktop. Windows/After Dark disk images are local research
inputs and are never included in the repository.
"""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import time


class Qmp:
    def __init__(self, path, timeout=15):
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.settimeout(timeout)
        try:
            self.socket.connect(str(path))
            self.stream = self.socket.makefile('rwb', buffering=0)
            greeting = self.read()
            if 'QMP' not in greeting:
                raise RuntimeError('Expected QEMU QMP greeting')
            self.call('qmp_capabilities')
        except BaseException:
            if hasattr(self, 'stream'):
                self.stream.close()
            self.socket.close()
            raise

    def read(self):
        line = self.stream.readline()
        if not line:
            raise RuntimeError('QMP connection closed')
        return json.loads(line)

    def call(self, execute, arguments=None):
        request = dict(execute=execute)
        if arguments is not None:
            request['arguments'] = arguments
        self.stream.write(json.dumps(request).encode() + b'\r\n')
        while True:
            reply = self.read()
            if 'error' in reply:
                raise RuntimeError(reply['error'])
            if 'return' in reply:
                return reply['return']

    def keys(self, keys, hold_ms=50):
        return self.call('send-key', {'keys': [dict(type='qcode', data=k)
                                              for k in keys.split('-')], 'hold-time': hold_ms})

    def text(self, value):
        special = {' ': 'spc', ':': 'shift-semicolon', '\\': 'backslash',
                   '/': 'slash', '.': 'dot', '-': 'minus', '_': 'shift-minus',
                   '=': 'equal', '+': 'shift-equal', '\n': 'ret',
                   '"': 'shift-apostrophe', ',': 'comma', '?': 'shift-slash'}
        for char in value:
            if char in special:
                keys = special[char]
            elif char.isascii() and char.isalnum():
                keys = ('shift-' if char.isupper() else '') + char.lower()
            else:
                raise ValueError('Unsupported guest keyboard character: ' + repr(char))
            self.keys(keys)
            time.sleep(.075)

    def screenshot(self, path):
        path = Path(path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.call('screendump', dict(filename=str(path), format='png'))
        return path

    def close(self):
        self.stream.close()
        self.socket.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--socket', type=Path, required=True)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status')
    commands.add_parser('stop')
    commands.add_parser('pause')
    commands.add_parser('resume')
    start = commands.add_parser('start')
    start.add_argument('--disk', type=Path, required=True)
    start.add_argument('--floppy', type=Path)
    start.add_argument('--audio', type=Path, required=True)
    start.add_argument('--daemonize', action='store_true',
                       help='Detach QEMU from the calling research session; stop explicitly with QMP')
    start.add_argument('--pidfile', type=Path, help='Unique QEMU PID file, required with --daemonize')
    start.add_argument('--icount-shift', type=int, choices=range(0, 11),
                       help='Optional TCG instruction clock (2^N ns/instruction); not cycle accurate')
    shot = commands.add_parser('screenshot'); shot.add_argument('output', type=Path)
    keys = commands.add_parser('keys'); keys.add_argument('keys', nargs='+')
    text = commands.add_parser('type'); text.add_argument('text')
    hmp = commands.add_parser('hmp'); hmp.add_argument('text')
    capture = commands.add_parser('capture')
    capture.add_argument('output', type=Path)
    capture.add_argument('--seconds', type=float, default=30)
    capture.add_argument('--fps', type=float, default=10)
    args = parser.parse_args()
    if args.command == 'start':
        if args.socket.exists() or args.socket.is_symlink():
            parser.error('Refusing an existing QMP socket path')
        if args.audio.exists():
            parser.error('Refusing to overwrite an existing audio capture')
        if args.daemonize != bool(args.pidfile):
            parser.error('--daemonize and --pidfile must be supplied together')
        if args.pidfile:
            if args.pidfile.exists():parser.error('Refusing an existing PID file')
            args.pidfile.parent.mkdir(parents=True, exist_ok=True)
        args.socket.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        args.audio.parent.mkdir(parents=True, exist_ok=True)
        command = ['qemu-system-i386', '-name', 'after-dark-wfw311-reference',
                   '-machine', 'pc,accel=tcg,pcspk-audiodev=refaudio',
                   '-cpu', 'pentium', '-m', '32', '-smp', '1',
                   '-rtc', 'base=1993-11-08T12:00:00,clock=vm',
                   '-drive', f'file={args.disk.resolve()},format=raw,if=ide,index=0',
                   '-boot', 'order=c', '-nic', 'none', '-vga', 'cirrus',
                   '-display', 'none', '-serial', 'none', '-parallel', 'none',
                   '-monitor', 'none', '-qmp', f'unix:{args.socket.resolve()},server=on,wait=off',
                   '-audiodev', f'wav,id=refaudio,path={args.audio.resolve()}',
                   '-device', 'sb16,audiodev=refaudio,iobase=0x220,irq=5,dma=1,dma16=5',
                   '-sandbox', 'on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny']
        if args.floppy:
            command += ['-drive', f'file={args.floppy.resolve()},format=raw,if=floppy,index=0,readonly=on']
        if args.icount_shift is not None:
            command += ['-icount', f'shift={args.icount_shift},align=on,sleep=on']
        if args.daemonize:
            # QEMU's own -daemonize forks after seccomp setup, conflicting
            # with spawn=deny. Detach the launcher before QEMU enables its
            # unchanged sandbox, keeping the VM outside this command's group.
            log = args.pidfile.with_suffix('.log')
            if log.exists():parser.error('Refusing to overwrite an existing QEMU log')
            command += ['-pidfile', str(args.pidfile.resolve())]
            with log.open('xb') as stream:
                process = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                    stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        raise RuntimeError('Detached QEMU failed: ' + log.read_text(errors='replace'))
                    if args.pidfile.exists() and args.socket.exists():
                        try:
                            ready = Qmp(args.socket, timeout=.5)
                        except (ConnectionRefusedError, FileNotFoundError, TimeoutError):
                            time.sleep(.05)
                            continue
                        try: ready.call('query-status')
                        finally: ready.close()
                        print(json.dumps(dict(daemonized=True, pid=process.pid,
                            socket=str(args.socket.resolve()), pidfile=str(args.pidfile.resolve()), log=str(log))))
                        return
                    time.sleep(.05)
                raise RuntimeError('Detached QEMU did not become ready; see ' + str(log))
            except BaseException:
                if process.poll() is None:
                    process.terminate()
                    try: process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                raise
        raise SystemExit(subprocess.call(command))
    qmp = Qmp(args.socket)
    try:
        if args.command == 'status':
            print(json.dumps(qmp.call('query-status')))
        elif args.command in ('stop', 'pause', 'resume'):
            qmp.call(dict(stop='quit', pause='stop', resume='cont')[args.command])
        elif args.command == 'screenshot':
            print(qmp.screenshot(args.output))
        elif args.command == 'keys':
            for sequence in args.keys:
                # Old Windows message handling can miss short repeated menu
                # keys under instruction counting. Leave a distinct key-up.
                qmp.keys(sequence, hold_ms=150); time.sleep(.35)
        elif args.command == 'type':
            qmp.text(args.text)
        elif args.command == 'hmp':
            print(qmp.call('human-monitor-command', {'command-line': args.text}))
        elif args.command == 'capture':
            if not 0 < args.seconds <= 1800 or not 0 < args.fps <= 30:
                parser.error('Capture supports 0–1800 seconds at up to 30 fps')
            if args.output.exists() and any(args.output.iterdir()):
                parser.error('Refusing to overwrite an existing reference take')
            args.output.mkdir(parents=True, exist_ok=True)
            start = time.monotonic(); deadline = start + args.seconds; frame = 0
            with (args.output / 'frames.jsonl').open('w') as log:
                while time.monotonic() < deadline:
                    before = time.monotonic()
                    path = qmp.screenshot(args.output / f'{frame:06d}.png')
                    after = time.monotonic()
                    log.write(json.dumps(dict(frame=frame, file=path.name,
                                             requested=before-start, completed=after-start,
                                             wallTimeNs=time.time_ns()))+'\n')
                    frame += 1
                    time.sleep(max(0, start + frame / args.fps - time.monotonic()))
            print(json.dumps(dict(frames=frame, elapsed=time.monotonic()-start)))
    finally:
        qmp.close()


if __name__ == '__main__':
    main()
