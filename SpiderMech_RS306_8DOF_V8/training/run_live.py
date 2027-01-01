"""Run simulation training and real telemetry in parallel.
Optional MuJoCo viewer uses the current simulation checkpoint, never servo control.
"""
import argparse
from datetime import datetime
import importlib.util
from pathlib import Path
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--steps', type=int, default=65536)
    parser.add_argument('--resume', type=Path, default=HERE/'walk/policy.zip')
    transport_group=parser.add_mutually_exclusive_group()
    transport_group.add_argument('--mqtt', default='mqtt://myoupip.com:1883')
    transport_group.add_argument('--http', help='robot LAN IP, bypass MQTT')
    parser.add_argument('--topic', default='robot8dof/spider/telemetry')
    parser.add_argument('--exit-after-training', action='store_true', help='stop capture when PPO finishes (for smoke tests)')
    parser.add_argument('--view', action='store_true', help='open live simulation viewer')
    args = parser.parse_args()
    if sys.prefix == sys.base_prefix:
        parser.error('Run with .venv/bin/python run_live.py')
    if args.steps < 1024:
        parser.error('--steps must be >= 1024')
    if not args.resume.is_file():
        parser.error(f'Checkpoint not found: {args.resume}')
    required = ['mujoco', 'stable_baselines3', 'torch'] + ([] if args.http else ['paho'])
    missing = [name for name in required if importlib.util.find_spec(name) is None]
    if missing:
        parser.error(f'Missing {", ".join(missing)}. Run .venv/bin/python -m pip install -r requirements.txt')
    mjpython = Path(sys.executable).with_name('mjpython')
    if args.view and not mjpython.is_file():
        parser.error('mjpython not found in the current virtual environment')
    root = HERE/'runs'/('live_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    root.mkdir(parents=True)
    log = root/'robot.jsonl'
    output = root/'simulation'
    live = root/'live.zip'
    processes = {}

    def launch(name, cmd):
        processes[name] = subprocess.Popen([str(arg) for arg in cmd], cwd=HERE,
                                            start_new_session=True)
        return processes[name]

    print(f'Session: {root}\nReal data: {log}\nSimulation checkpoints: {output}', flush=True)
    transport='LAN' if args.http else 'MQTT'
    print(f'{transport} receives measurements only. Ctrl+C stops the PC session.', flush=True)
    try:
        input_args=['--http', args.http] if args.http else ['--mqtt', args.mqtt, '--topic', args.topic]
        collector = launch(transport, [sys.executable, '-u', 'collect_robot.py', *input_args, '--out', log])
        trainer = launch('PPO', [sys.executable, '-u', 'train.py', '--task', 'walk',
                                 '--steps', args.steps, '--resume', args.resume.resolve(),
                                 '--out', output, '--live', live])
        if args.view:
            launch('Viewer', [mjpython, '-u', 'play.py', args.resume.resolve(), '--watch-policy', live])
        collector_reported = False
        while trainer.poll() is None:
            if collector.poll() is not None and not collector_reported:
                print(f'[{transport}] Collector exited ({collector.returncode}); simulation continues without real data.', flush=True)
                collector_reported = True
            time.sleep(.5)
        print(f'[PPO] Finished with exit code {trainer.returncode}', flush=True)
        if not args.exit_after_training and collector.poll() is None:
            print(f'[{transport}] Continuing real data capture until Ctrl+C.', flush=True)
            while collector.poll() is None:
                time.sleep(.5)
        return trainer.returncode
    except KeyboardInterrupt:
        print('\nStopping session. Completed checkpoints and data are retained.', flush=True)
        return 130
    finally:
        for process in processes.values():
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
        for process in processes.values():
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        if log.exists():
            with log.open() as samples:
                print(f'Real records: {sum(1 for _ in samples)} | {log}', flush=True)
        print(f'Session files: {root}', flush=True)


if __name__ == '__main__':
    sys.exit(main())
