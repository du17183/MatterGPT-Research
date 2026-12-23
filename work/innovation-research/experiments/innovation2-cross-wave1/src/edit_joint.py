"""Place simultaneous edits into distinct redundant lanes of the same six-candidate pool."""
from copy import deepcopy
import os

from edit import ROOT, Grammar, Masks, c2_check, choose, native_checks, read, snapshot, write
from edit_kernel import canonical, legal_edits, structure, summarize


def redundant_lanes(signatures, route):
    if not all(signatures[i][1] for i in route):
        return []
    seen = set()
    redundant = []
    for index in route:
        key = signatures[index][0]
        if key in seen:
            redundant.append(index)
        seen.add(key)
    return list(reversed(redundant))


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES') == ''
    raw = ROOT/'raw'
    vocab = read(snapshot)
    grammar = Grammar(vocab['stoi'])
    masks = Masks(grammar)
    panel = read(raw/'edit-plan.json')
    all_proposals = []
    for record in panel:
        species = record['forced_site_species']
        rows = record['original_queue']
        signatures = summarize(rows)
        redundant = redundant_lanes(signatures, record['original_route'])
        record['joint_candidates'] = {}
        for lane in redundant:
            head = rows[lane]['slices'].split()
            end = next(i for i, w in enumerate(head) if w.isdecimal())
            proposals, _ = legal_edits(rows[lane], 'voltage', species, head[:end+1],
                                        {key for key, good in signatures if good}, grammar, masks, c2_check)
            record['joint_candidates'][lane] = proposals
            all_proposals.extend(proposals)

    native_checks(all_proposals, vocab)
    staged = raw/'input-joint_voltage'
    staged.mkdir(exist_ok=True)
    for i, record in enumerate(panel):
        rows = deepcopy(record['original_queue'])
        new_keys = set()
        proposed = []
        for lane, options in record['joint_candidates'].items():
            for option in options:
                if not option['native']:
                    continue
                words = option['text'].split()
                key = canonical(structure(words)[0])
                if key in new_keys:
                    continue
                new_keys.add(key)
                proposed.append(lane)
                rows[lane].update(slices=option['text'], tokens=option['token_count'],
                                  native_parse=True, proposal_kind='joint_voltage')
                break

        route = choose(rows, 3, True, True)[1]
        eligible = [lane for lane in proposed if lane in route]
        record['joint'] = dict(edited_lanes=proposed, route=route, submitted_edits=eligible)
        write(staged/f'pool_{i:03d}.json', dict(
            requests=[dict(rows[i], proposal_draw=i) for i in route],
            metrics=dict(start=0.0, source='archived_proposals_plus_concurrent_edit', gpu_proposals=6,
                         edited_lanes=proposed, route=route)))
    write(raw/'joint-plan.json', panel)
    print('Joint edits', sum(bool(r['joint']['submitted_edits']) for r in panel),
          'pools,', sum(len(r['joint']['submitted_edits']) for r in panel), 'replacement slots')


if __name__=='__main__':
    main()
