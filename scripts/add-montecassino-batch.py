#!/usr/bin/env python3
"""Add the roadside polygonal wall at Casinum and Stone Riddles' walkthrough."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
NAME = 'Montecassino Polygonal Walls (Casinum)'
SITE = {
    'n': NAME, 'lat': 41.4895, 'lng': 13.8116,
    'cat': 'megalithic', 'region': 'Europe', 'tier': 2,
    'criteria': ['polygonal'],
    'desc': (
        'The walls of ancient Casinum climbed from the town to the acropolis on Montecassino. '
        'Beside the road just below the abbey, many-sided blocks sit alongside squarer stones and later repairs. '
        'At 2:20 in the Stone Riddles walkthrough, Deborah stands beside one of the largest blocks for scale.'
    ),
    'sources': [
        {'label': 'Treccani, the acropolis of Casinum',
         'url': 'https://www.treccani.it/enciclopedia/l-italia-preromana-i-siti-laziali-cassino_%28Il-Mondo-dell%27Archeologia%29/'},
        {'label': 'Megalithic Minutiae, roadside photographs and coordinates',
         'url': 'https://megalithicminutiae.com/cassino/'},
    ],
}
FILM = {
    'id': 'Cw4MT3YafUI', 'title': 'Massive Blocks at the Wall of Montecassino',
    'cr': 'stoneriddles', 'added': '2026-12-17', 'published': '2026-12-10',
    'polygonalStart': 140,
}


def main():
    files = ['sites', 'countries', 'site-intros', 'site-features', 'search-aliases', 'tags', 'videos']
    data = {key: json.loads((DATA / (key + '.json')).read_text()) for key in files}
    creators = json.loads((DATA / 'creators.json').read_text())
    if creators[FILM['cr']]['handle'] != '@StoneRiddles':
        raise ValueError('Check the Stone Riddles credit')
    if not any(s['n'] == NAME for s in data['sites']):
        data['sites'].append(SITE)
    data['countries'][NAME] = 'Italy'
    data['site-intros'][NAME] = 'Follow the angled joints around the massive block beside the road to Montecassino Abbey.'
    data['tags'][NAME] = 'monte cassino casinum via montecassino acropolis lazio italy polygonal walls stone riddles'
    for alias in ['monte cassino', 'monte casino', 'montecasino', 'casinum']:
        data['search-aliases'][alias] = 'montecassino'
    features = data['site-features'].setdefault(NAME, [])
    if 'polygonal' not in features:
        features.append('polygonal')
    videos = data['videos'].setdefault(NAME, [])
    if not any(v['id'] == FILM['id'] for v in videos):
        videos.append(FILM)
    for key, value in data.items():
        (DATA / (key + '.json')).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
