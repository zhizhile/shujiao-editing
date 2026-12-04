import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from hybrid_retime import prepare, srt_text, verify_export


class HybridRetimeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / 'source.mp4'
        self.source.write_bytes(b'test media')
        self.media_copy = Path(temp.name) / 'copied.mp4'
        self.media_copy.write_bytes(self.source.read_bytes())
        self.plan = dict(fps=30, sources={'main': {'path': str(self.source), 'duration': 20}},
                         takes=[dict(source='main', start=2, end=6, speed=1.2),
                                dict(source='main', start=8, end=12, speed=1.1)],
                         captions=[dict(text='First', start=0, end=4), dict(text='Second', start=4, end=8)])
        self.assets = {'main': 'asset'}

    def test_subtitles_follow_contiguous_target_frames(self):
        result = prepare(self.plan, self.assets)
        self.assertEqual(result['duration_frames'], 209)
        self.assertEqual(result['adds'][1]['sourceIn'], 8_000_000)
        self.assertEqual(result['adds'][1]['playbackRate'], 120 / 109)
        self.assertEqual([(item['start_frame'], item['end_frame']) for item in result['captions']],
                         [(0, 100), (100, 209)])
        self.assertIn('00:00:03,333 --> 00:00:06,967', srt_text(result))

    def test_rejects_timings_that_would_be_stale_or_collapsed(self):
        with self.assertRaisesRegex(ValueError, 'packaging'):
            prepare(dict(self.plan, sounds=[{'start': 2}]), self.assets)
        with self.assertRaisesRegex(ValueError, 'too-short'):
            prepare(dict(self.plan, captions=[{'text': 'Too short', 'start': 0, 'end': .01}]), self.assets)

    def test_requires_correct_source_range_and_editable_speed(self):
        plan = dict(self.plan, takes=self.plan['takes'][:1], captions=[])
        prepared = prepare(plan, self.assets)
        segment = dict(material_id='video', speed=1.2, extra_material_refs=['speed'],
                       source_timerange={'start': 2_000_000, 'duration': 4_000_000},
                       target_timerange={'start': 0, 'duration': 3_333_333})
        draft = dict(fps=30, duration=3_333_333, tracks=[dict(type='video', segments=[segment])],
                     materials=dict(videos=[dict(id='video', path=str(self.media_copy))],
                                    speeds=[dict(id='speed', speed=1.2)]))
        self.assertEqual(verify_export(prepared, draft)['segments_verified'], 1)
        broken = copy.deepcopy(draft)
        broken['tracks'][0]['segments'][0]['source_timerange']['duration'] = 3_333_333
        with self.assertRaisesRegex(ValueError, 'source bounds'):
            verify_export(prepared, broken)
        draft['materials']['speeds'] = []
        with self.assertRaisesRegex(ValueError, 'editable speed'):
            verify_export(prepared, draft)
