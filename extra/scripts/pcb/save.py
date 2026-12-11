"""Guarda la placa (SaveDocument crudo), reintenta mientras KiCad este ocupado. save.py <sock>"""
import sys, time, json
from kapi import Api, M
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
for i in range(30):
    try:
        s = M('kiapi.common.commands.SaveDocument')(); s.document.CopyFrom(doc)
        api.call(s, 'google.protobuf.Empty') if False else api.c.send(s, M('google.protobuf.Empty')); print('guardado', i); break
    except Exception as e:
        print(i, str(e)[:80]); time.sleep(4)
