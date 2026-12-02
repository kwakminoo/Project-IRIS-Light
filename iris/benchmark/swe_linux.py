"""Trusted Linux grading process; the model never sees this worker or its socket."""
import contextlib
import json
import signal
import sys


def main():
    request = json.load(sys.stdin)
    def expired(signum, frame):
        raise TimeoutError('official evaluator time budget exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(request['timeout'])
    with contextlib.redirect_stdout(sys.stderr):
        import docker
        from swebench.harness.test_spec.test_spec import TestSpec
        from swebench.harness.run_evaluation import run_instance
        spec = TestSpec(**request['spec'])
        client = docker.from_env()
        if client.images.get(spec.instance_image_key).id != request['expected_image_id']:
            raise RuntimeError('Docker instance image changed before official grading')
        original_create = client.containers.create
        def isolated_create(*args, **kwargs):
            kwargs.update(network_disabled=True, mem_limit='4g', nano_cpus=2_000_000_000,
                          pids_limit=256, labels={'iris.benchmark': request['run_id']})
            return original_create(*args, **kwargs)
        client.containers.create = isolated_create
        value = run_instance(spec, request['prediction'], False, False, client,
                             request['run_id'], timeout=max(1, request['timeout'] - 15))
    signal.alarm(0)
    print(json.dumps(value))


if __name__ == '__main__':
    main()
