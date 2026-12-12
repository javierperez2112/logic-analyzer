"""Minimal client for the Backplane KiCad IPC API using the runtime's own descriptor set (api.desc)."""
import os, sys
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory, any_pb2
from kipy.client import KiCadClient

DESC = 'C:/Users/jbplo/AppData/Local/Backplane/kicad/10.99.0-bp.13.5/share/backplane/api.desc'
_fds = descriptor_pb2.FileDescriptorSet()
_fds.ParseFromString(open(DESC, 'rb').read())
POOL = descriptor_pool.DescriptorPool()
for _f in _fds.file:
    POOL.Add(_f)


def M(name):
    return message_factory.GetMessageClass(POOL.FindMessageTypeByName(name))


def enum(name, value):
    return POOL.FindEnumTypeByName(name).values_by_name[value].number


class Api:
    def __init__(self, sock):
        self.c = KiCadClient('ipc://' + sock, 'instrumento-pcb-%d' % os.getpid(), os.environ.get('KICAD_API_TOKEN', ''), 20000)

    def call(self, cmd, resp):
        import time
        for i in range(120):
            try:
                return self.c.send(cmd, M(resp))
            except Exception as e:
                if 'task is running' in str(e) and i < 119:
                    time.sleep(1.0)
                    continue
                raise

    def board_doc(self, proj_dir, fname='instrumento.kicad_pcb', name='instrumento'):
        d = M('kiapi.common.types.DocumentSpecifier')()
        d.type = enum('kiapi.common.types.DocumentType', 'DOCTYPE_PCB')
        d.board_filename = fname
        d.project.name = name
        d.project.path = proj_dir
        return d


def pack(msg):
    a = any_pb2.Any()
    a.Pack(msg)
    return a
