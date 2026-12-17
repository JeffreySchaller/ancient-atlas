#!/usr/bin/env python3
"""Build the December walkthrough selection from the reviewed channel records."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
REVIEW = ROOT / 'docs/research/walkthrough-review-2026-12-17.json'
NEW = [
    ('Venafro Polygonal Terraces', 41.4840, 14.0307, 'megalithic',
     'Find the L-shaped block in the retaining wall among the olive trees.',
     'Large limestone blocks support terraces among the olive groves above Venafro in Molise. The walls follow the hillside below the ruins of Madonna della Libera. Archaeologists have proposed a Roman villa or a sanctuary here. A cistern survives upslope.',
     'Madonna della Libera Venafrum Campaglione Mura Ciclopiche',
     [('Regional Olive Park of Venafro', 'https://www.parcodellolivodivenafro.eu/punti-di-interesse/punto-2'),
      ('Megalithic Minutiae, terrace photographs and coordinates', 'https://megalithicminutiae.com/venafro/')]),
    ('San Pietro di Cantoni (Sepino)', 41.4310, 14.6011, 'temple',
     'Trace the fitted stones of the sanctuary enclosure above the Tammaro valley.',
     'Polygonal walls enclose a roughly triangular terrace on the slope between Terravecchia and the Roman town of Saepinum. A temple stood on this level ground. Builders later incorporated part of it into a church, adding an apse and dividing the interior into three aisles.',
     'Italic Sanctuary Sanniti Molise Santuario Italico',
     [('University of Perugia, excavation summary', 'https://www.archeomedia.net/wp-content/uploads/2014/05/Scavi_2014_UniPG_rid.pdf#page=10'),
      ('Pro Sepino, sanctuary history', 'https://www.sepino.net/turismo/c38-pacchetti-turistici-itinerari-a-sepino-ed-in-molise/il-santuario-italico-di-spietro-di-cantoni/'),
      ('Ruggieri and Napolitano, temple survey', 'https://www.righel40.altervista.org/Cantoni/cantoni.htm')]),
    ('Saepinum (Altilia)', 41.43443, 14.61752, 'city',
     'Walk through the arches around the Roman theatre and look up at the houses above the seats.',
     'At Altilia, near modern Sepino in Molise, the streets of Roman Saepinum meet beside the forum. The theatre preserves a second chapter of the town’s history. Later houses follow the curve of the ancient seating.',
     'Sepino romana Molise teatro romano',
     [('Italian Ministry of Culture, Saepinum', 'https://museimolise.cultura.gov.it/en/luoghi/excavations-of-saepinum-and-museum-of-the-city-and-territory/'),
      ('Saepinum theatre location', 'https://mapcarta.com/N12117134790')]),
]


def main():
    keys = ['sites', 'countries', 'site-features', 'site-intros', 'videos', 'tags']
    data = {k: json.loads((DATA / (k+'.json')).read_text()) for k in keys}
    creators = json.loads((DATA / 'creators.json').read_text())
    places = {s['n']: s for s in data['sites']}
    for name, lat, lng, category, intro, desc, tags, sources in NEW:
        if name not in places:
            places[name] = dict(n=name, lat=lat, lng=lng, cat=category, region='Europe',
                                tier=3, desc=desc, sources=[dict(label=a, url=b) for a, b in sources])
            data['sites'].append(places[name])
        data['countries'][name] = 'Italy'
        data['site-intros'][name] = intro
        data['tags'][name] = (name+' '+tags+' Italy Stone Riddles').lower()
    films = json.loads(REVIEW.read_text())
    assert len(films) == len({v['id'] for v in films}) == 17
    for item in films:
        name = item['site']
        assert name in places and item['cr'] in creators
        assert re.fullmatch(r'[A-Za-z0-9_-]{11}', item['id'])
        if item.get('polygonalStart'):
            for ids in [data['site-features'].setdefault(name, []), places[name].setdefault('criteria', [])]:
                if 'polygonal' not in ids:
                    ids.append('polygonal')
        film = {k: item[k] for k in ['id','title','cr','published','t','polygonalStart'] if k in item}
        film['added'] = '2026-12-17'
        videos = data['videos'].setdefault(name, [])
        match = next((v for v in videos if v['id'] == film['id']), None)
        if match is None:
            videos.append(film)
        else:
            assert match == film, name
    for k in keys:
        (DATA / (k+'.json')).write_text(json.dumps(data[k], ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
