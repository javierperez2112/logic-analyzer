import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
ec = M('kiapi.common.commands.EndCommit')()
ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT')
ec.message = 'borrar ruteo ADC1'
try: print(api.call(ec, 'kiapi.common.commands.EndCommitResponse'))
except Exception as e: print('ERR', e)
