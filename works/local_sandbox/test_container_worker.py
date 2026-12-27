"""Тесты контракта rootless Docker-adapter: mock daemon, никаких контейнеров."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from . import container_worker as w
from .protocol import Job, Outcome, ProtocolError

IMAGE = 'sha256:' + 'a' * 64
CID = 'b' * 64
NAME = 'am-runner-' + 'c' * 32
CONFIG = w.Config(IMAGE, Path('/usr/bin/docker'), Path('/run/user/1000/docker.sock'),
                  Path('/run/user/1000/am-runner-empty-config'), Path('/run/user/1000/am-runner.lock'))
ENV = [key+'='+value for key,value in w.CONTAINER_ENV.items()]
INFO = {'SecurityOptions': ['name=rootless', 'name=seccomp,profile=builtin', 'name=apparmor'],
        'OSType': 'linux', 'CgroupVersion': '2', 'CgroupDriver': 'systemd',
        'MemoryLimit': True, 'SwapLimit': True, 'PidsLimit': True, 'CPUCfsQuota': True}
JOB = Job.from_mapping({'language':'python', 'code':'print(2+3)', 'stdin':'', 'files':{}, 'prelude':''})


def container(name=NAME):
    return {'Id': CID, 'Name': '/' + name, 'Image': IMAGE,
            'State': {'Status': 'created', 'Running': False},
            'Config': {'Env': list(ENV), 'Labels': {w.LABEL: '1', w.LABEL + '.job': name}, 'User': '65532:65532',
                       'WorkingDir': '/work', 'Entrypoint': [w.ENTRYPOINT], 'Cmd': ['--protocol-v1'],
                       'OpenStdin': True, 'Tty': False, 'Volumes': None, 'ExposedPorts': None},
            'HostConfig': {'Privileged': False, 'ReadonlyRootfs': True, 'NetworkMode': 'none',
                           'IpcMode': 'private', 'CgroupnsMode': 'private', 'PidMode': '', 'UTSMode': '',
                           'UsernsMode': '', 'Runtime': 'runc', 'CapDrop': ['ALL'], 'CapAdd': None,
                           'SecurityOpt': ['no-new-privileges=true'], 'PublishAllPorts': False, 'AutoRemove': False,
                           'Tmpfs': deepcopy(w.TMPFS), 'Memory': w.MEMORY, 'MemorySwap': w.MEMORY,
                           'NanoCpus': w.NANO_CPUS, 'PidsLimit': w.PIDS,
                           'Ulimits': [{'Name':'nofile','Soft':128,'Hard':128}], 'LogConfig':{'Type':'none'},
                           'RestartPolicy':{'Name':'no'}}, 'Mounts': []}


def wire(obj):
    return json.dumps(obj).encode('utf-8')


class FakeDaemon:
    def __init__(self):
        self.calls = []
        self.created = False
        self.name = None
        self.info = deepcopy(INFO)
        self.image = [{'Id': IMAGE, 'Os': 'linux', 'Config': {'Env':list(ENV), 'Entrypoint':[w.ENTRYPOINT],
                        'Labels':{'org.algorithmmaster.protocol':'1'}, 'Volumes':None, 'OnBuild':None}}]
        self.mutate = None
        self.fail_start = False
        self.fail_rm = False
        self.fail_create = False
        self.stale = False
        self.bad_wire = False

    def __call__(self, argv, data, *, env, timeout):
        assert argv[:5] == [str(CONFIG.docker_binary), '--config', str(CONFIG.empty_cli_config),
                            '--host', 'unix://' + str(CONFIG.socket)]
        assert env == {'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent', 'LANG':'C.UTF-8'}
        args = argv[5:]
        self.calls.append((args, data, timeout))
        if args[0] == 'info':
            out = wire(self.info)
        elif args[:2] == ['image', 'inspect']:
            out = wire(self.image)
        elif args[:2] == ['container', 'ls']:
            out = (CID + '\n').encode() if self.created or self.stale else b''
        elif args[:2] == ['container', 'create']:
            self.name = args[args.index('--name')+1]
            self.created = True
            if self.fail_create:
                return w.CommandResult(1,b'',b'error')
            out = CID.encode() + b'\n'
        elif args[:2] == ['container', 'inspect']:
            obj = container(self.name)
            if self.mutate:
                self.mutate(obj)
            out = wire([obj])
        elif args[:2] == ['container', 'start']:
            if self.fail_start:
                return w.CommandResult(-1,b'',b'',timeout=True)
            out = b'not-json' if self.bad_wire else wire({'version':1,'status':'success','stdout':'5\n','stderr':'','files':{}})
        elif args[:2] == ['container', 'rm']:
            assert args == ['container','rm','-f',CID]
            if self.fail_rm:
                return w.CommandResult(1,b'',b'error')
            self.created = False
            out = CID.encode()
        else:
            raise AssertionError(args)
        return w.CommandResult(0,out,b'')


class ProtocolTests(unittest.TestCase):
    def test_strict_contract(self):
        valid = {'language':'python','code':'print(1)','stdin':'','files':{'out.txt':None},'prelude':''}
        self.assertIn(b'out.txt', Job.from_mapping(valid).wire())
        for change in ({'language':'shell'}, {'code':'x'*32769}, {'stdin':'\x00'},
                       {'files':{'../file':'secret'}}, {'files':{'C:\\file':'x'}},
                       {'files':{'submission.py':'x'}}, {'files':{'a/b':'x'}},
                       {'files':{'data.txt':'x'*8193}}, {'privileged':True}):
            with self.subTest(change=str(change)[:60]), self.assertRaises(ProtocolError):
                Job.from_mapping({**valid, **change})

    def test_duplicate_keys_and_invalid_output(self):
        from .protocol import load_json
        with self.assertRaises(ProtocolError):
            load_json(b'{"a":1,"a":2}')
        valid = {'version':1,'status':'success','stdout':'5\n','stderr':'','files':{}}
        for change in ({'version':2},{'stdout':'a'*10001},{'files':{'unrequested':'secret'}},{'status':'graded'}):
            with self.subTest(change=str(change)[:50]), self.assertRaises(ProtocolError):
                Outcome.from_wire(wire({**valid, **change}), JOB)


class PreflightTests(unittest.TestCase):
    def test_non_rootless_or_missing_limits_rejected(self):
        for change in ({'SecurityOptions':[]}, {'SecurityOptions':['name=rootless']}, {'OSType':'windows'},
                       {'CgroupVersion':'1'},{'CgroupDriver':'cgroupfs'},{'PidsLimit':False}, {'SwapLimit':False}):
            with self.subTest(change=change), self.assertRaises(w.Denied):
                w.validate_info({**INFO,**change})
        w.validate_info(INFO)

    def test_image_id_and_volume(self):
        daemon = FakeDaemon()
        w.validate_image(wire(daemon.image), IMAGE)
        daemon.image[0]['Config']['Volumes'] = {'/host':{}}
        with self.assertRaises(w.Denied):
            w.validate_image(wire(daemon.image), IMAGE)
        daemon.image[0]['Config']['Volumes'] = None
        with self.assertRaises(w.Denied):
            w.validate_image(wire(daemon.image), 'sha256:'+'1'*64)

    def test_reject_any_environment_injection(self):
        for extra in ('SECRET=synthetic', 'PATH=/unexpected', 'PYTHONPATH=/unexpected'):
            daemon = FakeDaemon()
            daemon.image[0]['Config']['Env'].append(extra)
            with self.subTest(extra=extra), self.assertRaises(w.Denied):
                w.validate_image(wire(daemon.image), IMAGE)
            obj = container()
            obj['Config']['Env'].append(extra)
            with self.subTest(container=extra), self.assertRaises(w.Denied):
                w.validate_container(obj, NAME, CID, IMAGE)

    def test_pinned_create_args(self):
        args = w.create_args(NAME,IMAGE)
        for required in ('--pull=never','--network=none','--read-only','--cap-drop=ALL','--user=65532:65532',
                         '--security-opt=no-new-privileges=true','--cpus=0.75','--pids-limit=64',
                         '--memory=512m','--memory-swap=512m','--log-driver=none','--no-healthcheck'):
            self.assertIn(required,args)
        for forbidden in ('--privileged','--device','--mount','--volume','-v','--env','--env-file','--publish','--rm'):
            self.assertNotIn(forbidden,args)
        with self.assertRaises(w.Denied):
            w.create_args(NAME,'ubuntu:latest')

    def test_actual_inspect_checks_tampering(self):
        w.validate_container(container(),NAME,CID,IMAGE)
        for key,val in {'Privileged':True,'ReadonlyRootfs':False,'NetworkMode':'host','IpcMode':'host',
                        'PidMode':'host','CgroupnsMode':'host','Runtime':'custom','CapAdd':['SYS_ADMIN'],
                        'SecurityOpt':['seccomp=unconfined'],'Memory':0,'MemorySwap':0,'PidsLimit':0,
                        'NanoCpus':0,'Binds':['/:/host'],'Devices':[{}],'Tmpfs':{},'Ulimits':[],
                        'PortBindings':{'22/tcp':[{}]},'LogConfig':{'Type':'json-file'},'Sysctls':{'bad':'1'}}.items():
            obj=container()
            obj['HostConfig'][key]=val
            with self.subTest(key=key), self.assertRaises(w.Denied):
                w.validate_container(obj,NAME,CID,IMAGE)
        obj=container();obj['Mounts']=[{'Type':'bind','Destination':'/host'}]
        with self.assertRaises(w.Denied):
            w.validate_container(obj,NAME,CID,IMAGE)

    def test_windows_default_denied(self):
        with patch.object(w.sys,'platform','win32'):
            result=w.run_approved('C:\\not-existing.json',JOB)
            self.assertEqual(result.status,'sandbox_unavailable')
            self.assertFalse(result.execution_attempted)


class MockLifecycleTests(unittest.TestCase):
    def test_inspect_before_code_and_confirm_cleanup(self):
        d=FakeDaemon();result=w.Worker(CONFIG,d)._run_locked(JOB)
        self.assertEqual(result.status,'success')
        self.assertTrue(result.manual_review and result.execution_attempted and result.cleanup_confirmed)
        self.assertEqual(result.output,'5\n')
        commands=[c[0][:2] for c in d.calls]
        self.assertLess(commands.index(['container','inspect']),commands.index(['container','start']))
        sent=[c for c in d.calls if c[1] is not None]
        self.assertEqual(len(sent),1)
        self.assertEqual(sent[0][0][:2],['container','start'])
        self.assertEqual(sent[0][1],JOB.wire())
        self.assertEqual(commands[-1],['container','ls'])
        self.assertFalse(d.created)

    def test_no_data_on_failed_preflight(self):
        for mutate in ('stale','bad-info','bad-image'):
            d=FakeDaemon()
            if mutate=='stale': d.stale=True
            elif mutate=='bad-info': d.info['MemoryLimit']=False
            else: d.image[0]['Id']='sha256:'+'7'*64
            with self.subTest(mutate=mutate), self.assertRaises(w.Denied):
                w.Worker(CONFIG,d)._run_locked(JOB)
            self.assertFalse(any(c[1] is not None for c in d.calls))
            self.assertFalse(any(c[0][:2]==['container','create'] for c in d.calls))

    def test_bad_inspect_prevents_start_and_uses_owned_cleanup(self):
        d=FakeDaemon();d.mutate=lambda obj: obj['HostConfig'].update(NetworkMode='host')
        result=w.Worker(CONFIG,d)._run_locked(JOB)
        self.assertEqual(result.status,'infrastructure_error')
        self.assertFalse(result.execution_attempted)
        self.assertTrue(result.cleanup_confirmed)
        self.assertFalse(any(c[1] is not None for c in d.calls))

    def test_failed_start_or_wire_is_manual_and_clean(self):
        for key in ('fail_start','bad_wire'):
            d=FakeDaemon();setattr(d,key,True)
            result=w.Worker(CONFIG,d)._run_locked(JOB)
            self.assertEqual(result.status,'infrastructure_error')
            self.assertTrue(result.execution_attempted and result.cleanup_confirmed and result.manual_review)
            self.assertEqual(result.output,'')

    def test_create_id_failure_with_owned_container_cleaned(self):
        d=FakeDaemon();d.fail_create=True
        result=w.Worker(CONFIG,d)._run_locked(JOB)
        self.assertFalse(result.execution_attempted)
        self.assertTrue(result.cleanup_confirmed)
        self.assertFalse(any(c[1] is not None for c in d.calls))

    def test_cleanup_failure_discards_successful_child_output(self):
        d=FakeDaemon();d.fail_rm=True
        result=w.Worker(CONFIG,d)._run_locked(JOB)
        self.assertEqual(result.status,'infrastructure_error')
        self.assertFalse(result.cleanup_confirmed)
        self.assertEqual(result.output,'')
        self.assertTrue(d.created)

    def test_wrong_owner_never_delete(self):
        d=FakeDaemon();d.mutate=lambda obj:obj['Config']['Labels'].update({w.LABEL+'.job':'other'})
        result=w.Worker(CONFIG,d)._run_locked(JOB)
        self.assertFalse(result.cleanup_confirmed)
        self.assertFalse(result.execution_attempted)
        self.assertFalse(any(c[0][:2]==['container','rm'] for c in d.calls))
        self.assertFalse(any(c[1] is not None for c in d.calls))


if __name__ == '__main__':
    unittest.main()
