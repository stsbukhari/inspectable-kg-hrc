"""Pooled statistics over seeds 0-3 (writes the content of pooled.txt to stdout).
python pool.py 0 1 2 3"""
import json, sys, statistics
sys.path.insert(0, '.')
from kg_repair import wilson, mcnemar
R = [json.load(open(f'results_seed{s}.json')) for s in sys.argv[1:]]
recs = [x for r in R for x in r['fa_records']]
fl = [x for x in recs if x['flipped']]
print('FA flipped', len(fl), '/', len(recs))
for k in ['con', 'shared', 'rand', 'nbr']:
    print(' hit', k, wilson(sum(x['hit_' + k] for x in fl), len(fl)))
print(' mcnemar con vs rand', mcnemar([x['hit_con'] for x in fl], [x['hit_rand'] for x in fl]),
      'vs shared', mcnemar([x['hit_con'] for x in fl], [x['hit_shared'] for x in fl]))
for k in ['restore_con', 'restore_nbr', 'restore_randdel', 'restore_con_imperfect']:
    print('  ' + k, wilson(sum(x[k] for x in fl), len(fl)))
print(' imperfect deleted true edge', wilson(sum(1 for x in fl if x['harm_con_imperfect'] > 0), len(fl)))
print(' edits con mean', round(statistics.mean(x['edits_con'] for x in fl), 2),
      'inj median', float(statistics.median(x['n_inj'] for x in fl)))
print('FC flipped', sum(r['FC']['flipped'] for r in R), 'abstain', sum(r['FC']['to_abstain'] for r in R),
      'median del', [r['FC']['median_deletions_to_flip'] for r in R], [r['FC']['median_frac_support_removed'] for r in R])
for b in (100, 400):
    fb = [x for r in R for x in r['FB'] if x['b'] == b]
    br = sum(x['broken'] for x in fb); reps = [y for x in fb for y in x['repairs']]
    print(f'FB{b} broken', br, 'of', sum(5 * r['n_terms'] for r in R),
          {k: wilson(sum(x['hits'][k] for x in fb), br) for k in ['con', 'rand', 'nbr']})
    au = [x['auroc_margin'] for x in fb if x['auroc_margin'] is not None]
    print('   single repair restored', wilson(sum(y['restored'] for y in reps), len(reps)),
          'propagated mean', round(statistics.mean(y['propagated'] for y in reps), 2),
          'repairs w harm', sum(1 for y in reps if y['harm'] > 0), '/', len(reps))
    print('   sequential still broken', sum(x['sequential']['still_broken'] for x in fb), '/', br,
          'auroc mean', round(statistics.mean(au), 3), 'range', round(min(au), 3), round(max(au), 3))
