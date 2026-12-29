"""Reads the last ProfileGPU table in the log and lists whatever takes longer than a given time. python costs.py [ms]"""
import re, sys
least = float(sys.argv[1]) if len(sys.argv) > 1 else .4; rows = []
for l in open('C:/Lasttideunreal/LastTide/Saved/Logs/LastTide.log', encoding='utf-8', errors='replace'):
    if 'LogRHI: Display:' not in l or ' ms ' not in l: continue
    ms = [float(x) for x in re.findall(r'([\d.]+) ms', l)]; cells = l.rstrip().rstrip('\u2503 ').split('\u2503'); name = cells[-1].rstrip()
    if len(ms) >= 2 and ms[1] >= least: print('%7.2f all %7.2f own %s' % (ms[1], ms[0], name.encode('ascii', 'replace').decode()))
