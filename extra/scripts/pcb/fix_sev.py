"""Restore DRC rule severities (lost by a SetBoardDesignRules without them). Usage: fix_sev.py <sock> <sev.json>"""
import sys, json
from google.protobuf import json_format
from kapi import Api, M
api = Api(sys.argv[1])
doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
g = M('kiapi.board.commands.GetBoardDesignRules')(); g.board.CopyFrom(doc)
r = api.call(g, 'kiapi.board.commands.BoardDesignRulesResponse')
rules = r.rules
del rules.severities[:]
for s in json.load(open(sys.argv[2])):
    json_format.ParseDict(s, rules.severities.add(), descriptor_pool=None)
s = M('kiapi.board.commands.SetBoardDesignRules')(); s.board.CopyFrom(doc); s.rules.CopyFrom(rules)
r2 = api.call(s, 'kiapi.board.commands.BoardDesignRulesResponse')
print(len(r2.rules.severities), r2.rules.constraints.min_clearance.value_nm)
