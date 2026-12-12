"""Guarda el proyecto (.kicad_pro: clases de red, reglas) con SaveDocument DOCTYPE_PROJECT. save_pro.py <sock>"""
import sys
from kapi import Api, M
from google.protobuf import empty_pb2
api = Api(sys.argv[1])
s = M('kiapi.common.commands.SaveDocument')(); s.document.type = 6
s.document.project.name = 'instrumento'; s.document.project.path = 'D:/Desktop/backplane-test/logic-analyzer/boards/instrumento'
try: api.c.send(s, empty_pb2.Empty); print('proyecto guardado')
except Exception as e: print('ERR', str(e)[:200])
