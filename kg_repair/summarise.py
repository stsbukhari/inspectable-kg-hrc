import json, sys, random
sys.path.insert(0, '.')
from kg_repair import wilson, mcnemar
def boot(xs, n=2000, seed=0):
    r = random.Random(seed); m = len(xs)
    if not m: return None
    v = sorted(sum(r.choice(xs) for _ in range(m)) / m for _ in range(n))
    return round(sum(xs)/m, 3), round(v[int(.025*n)], 3), round(v[int(.975*n)], 3)
out = {}
for s in sys.argv[1:]:
    r = json.load(open(f'results_seed{s}.json'))
    fl = [x for x in r['fa_records'] if x['flipped']]
    row = {'terms': r['n_terms'], 'FA_flipped': f"{len(fl)}/{len(r['fa_records'])}", 'FA_median_false_edges': r['FA']['median_inj_to_flip']}
    for k in ['con', 'shared', 'rand', 'nbr']:
        row['FA_hit_' + k] = wilson(sum(x['hit_' + k] for x in fl), len(fl))
    row['FA_mcnemar_con_vs_rand'] = mcnemar([x['hit_con'] for x in fl], [x['hit_rand'] for x in fl])
    row['FA_mcnemar_con_vs_nbr'] = mcnemar([x['hit_con'] for x in fl], [x['hit_nbr'] for x in fl])
    row['FA_restore_con'] = wilson(sum(x['restore_con'] for x in fl), len(fl))
    row['FA_restore_nbr'] = wilson(sum(x['restore_nbr'] for x in fl), len(fl))
    row['FA_restore_randdel'] = wilson(sum(x['restore_randdel'] for x in fl), len(fl))
    row['FA_restore_imperfect'] = wilson(sum(x['restore_con_imperfect'] for x in fl), len(fl))
    row['FA_imperfect_deleted_true_edge'] = wilson(sum(1 for x in fl if x['harm_con_imperfect'] > 0), len(fl))
    row['FC'] = {k: r['FC'][k] for k in ['flipped', 'median_deletions_to_flip', 'median_frac_support_removed', 'to_abstain']}
    for b in (100, 400):
        fb = [x for x in r['FB'] if x['b'] == b]
        br = sum(x['broken'] for x in fb)
        reps = [y for x in fb for y in x['repairs']]
        row[f'FB{b}'] = {'broken': br, 'of': 5 * r['n_terms'],
            'hit_con': wilson(sum(x['hits']['con'] for x in fb), br),
            'hit_rand': wilson(sum(x['hits']['rand'] for x in fb), br),
            'hit_nbr': wilson(sum(x['hits']['nbr'] for x in fb), br),
            'single_repair_restored': wilson(sum(y['restored'] for y in reps), len(reps)),
            'propagated_per_repair': boot([y['propagated'] for y in reps]),
            'repairs_with_harm': f"{sum(1 for y in reps if y['harm']>0)}/{len(reps)}",
            'sequential_still_broken': f"{sum(x['sequential']['still_broken'] for x in fb)}/{br}",
            'auroc_margin_mean': round(sum(x['auroc_margin'] for x in fb if x['auroc_margin'] is not None) / len(fb), 3),
            'auroc_margin_range': [round(min(x['auroc_margin'] for x in fb), 3), round(max(x['auroc_margin'] for x in fb), 3)]}
    row['appendix_all_intended'] = r['appendix_clean']
    out[s] = row
json.dump(out, open('summary.json', 'w'), indent=1)
for s, row in out.items():
    print('seed', s); [print(' ', k, v) for k, v in row.items() if k != 'appendix_all_intended']
