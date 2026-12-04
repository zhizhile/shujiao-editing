import copy
import json
import pathlib
import tempfile
import unittest
import wave
from unittest.mock import patch

from assemble import build


class VisualNumberTests(unittest.TestCase):
    def setUp(self):
        probe = patch('media_settings.probe_source', return_value={'fps': 25})
        probe.start(); self.addCleanup(probe.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        source = pathlib.Path(self.temp.name) / 'source.mp4'
        source.touch()
        self.plan = {'fps':25, 'sound_sentences':[{'text':'Synthetic geometry sentence.','start':0,'end':3}],
            'punchline_review': {'reason':'Synthetic geometry fixture; no humour candidates','candidates':[]},
            'canvas': {'width': 1080, 'height': 1920, 'ratio': '9:16'},
            'font': str(source),
            'sources': {'main': {'path': str(source), 'duration': 3, 'width': 1080, 'height': 1920}},
            'takes': [{'source': 'main', 'start': 0, 'end': 3}],
        }

    def test_rejects_text_and_nonfinite_position_before_writing(self):
        for value in ['move closer', '0.2', None, True, float('nan'), float('inf')]:
            with self.subTest(value=value):
                plan = copy.deepcopy(self.plan)
                plan['takes'][0]['x'] = value
                with self.assertRaisesRegex(ValueError, 'x.*finite number'):
                    build({'id':'fixture'}, plan)

    def test_overlay_and_caption_share_position_guard(self):
        for kind in ['overlays', 'captions']:
            with self.subTest(kind=kind):
                plan = copy.deepcopy(self.plan)
                plan[kind] = [{'source': 'main', 'text': 'hello', 'start': 0, 'end': 1, 'x': 'editorial reason'}]
                with self.assertRaisesRegex(ValueError, 'x.*finite number'):
                    build({'id':'fixture'}, plan)

    def test_rejects_non_numeric_keyframe(self):
        self.plan['takes'][0]['keys'] = {'KFTypeScaleX': [(0, 1), (1, 'closer')]}
        with self.assertRaisesRegex(ValueError, 'KFTypeScaleX.*finite number'):
            build({'id':'fixture'}, self.plan)

    def test_emphasis_is_one_editable_text_with_native_shadow(self):
        self.plan['editing_scope']='breath_captions_emphasis'
        self.plan['captions']=[{'text':'普通字幕','start':0,'end':1}]
        self.plan['titles']=[{'text':'重点','start':1,'end':2,'pop':False}]
        draft,_=build({'id':'fixture'},self.plan)
        texts=draft['materials']['texts']
        self.assertEqual(len(texts),2)
        caption,title=texts
        self.assertFalse(caption.get('has_shadow',False))
        self.assertEqual(caption['text_color'], '#241414')
        self.assertEqual(caption['background_color'], '#FFB7BD')
        self.assertEqual(title['text_color'],'#FFB7BD')
        self.assertEqual(title['shadow_color'],'#241414')
        self.assertEqual(len(json.loads(title['content'])['styles'][0]['shadows']),1)
        segments=[x for t in draft['tracks'] if t['type']=='text' for x in t['segments']]
        self.assertEqual(sum(x['material_id']==title['id'] for x in segments),1)

    def test_effects_and_music_use_distinct_tracks(self):
        cues = []
        for kind in ('music', 'sound'):
            path = pathlib.Path(self.temp.name) / f'{kind}.wav'
            with wave.open(str(path), 'wb') as audio:
                audio.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
                audio.writeframes(b'\0' * 16000)
            cues.append(dict(path=str(path), start=.4, kind=kind))
        self.plan.update(sounds=cues, sound_policy='sparse')
        draft, _ = build({'id': 'fixture'}, self.plan)
        kinds = {item['id']: item['type'] for item in draft['materials']['audios']}
        audio_tracks = [[kinds[segment['material_id']] for segment in track['segments']]
                        for track in draft['tracks'] if track['type'] == 'audio']
        self.assertEqual(audio_tracks, [['sound'], ['music']])

    def test_legacy_file_path_refuses_to_drop_variable_speed(self):
        self.plan['takes'][0]['speed'] = 1.2
        with self.assertRaisesRegex(ValueError, 'hybrid_retime'):
            build({'id': 'fixture'}, self.plan)

    def test_valid_geometry_is_preserved(self):
        self.plan['takes'][0].update(x=-0.2, y=0.1, scale=1.15, keys={'KFTypeScaleX': [(0, 1), (1, 1.15)]})
        draft, _ = build({'id':'fixture'}, self.plan)
        self.assertEqual(draft['fps'], 25)
        segment = draft['tracks'][0]['segments'][0]
        self.assertEqual(segment['clip']['transform'], {'x': -0.2, 'y': 0.1})
        self.assertEqual(segment['clip']['scale'], {'x': 1.15, 'y': 1.15})
        self.assertEqual(segment['common_keyframes'][0]['keyframe_list'][1]['values'], [1.15])




# These fixtures have dummy video files; real final-signal gate tests live in test_final_breaths.
def setUpModule():
    from unittest.mock import patch
    global _signal_patch
    _signal_patch = patch('assemble.require_breath_review', return_value={'fixture_only': True})
    _signal_patch.start()
def tearDownModule():
    _signal_patch.stop()

if __name__ == '__main__': unittest.main()
