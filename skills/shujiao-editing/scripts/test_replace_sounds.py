import copy
import unittest
from unittest.mock import patch
from replace_sounds import replace

class ReplaceTests(unittest.TestCase):
    def test_preserves_picture_text_native_effect_and_music(self):
        saved={'tracks':[{'type':'video','segments':[{'id':'v','extra_material_refs':['voice']}]},
                         {'type':'text','segments':[{'id':'caption'}]},
                         {'type':'audio','segments':[{'material_id':'old'}]},
                         {'type':'audio','segments':[{'material_id':'bgm'}]}],
               'materials':{'audios':[{'id':'old','type':'sound'},{'id':'bgm','type':'music'}],
                            'audio_effects':[{'id':'voice','name':'扩音器'}],'texts':[{'id':'caption'}]}}
        fresh={'tracks':[{'type':'audio','segments':[{'material_id':'new'}]}],
               'materials':{'audios':[{'id':'new','type':'sound'}]}}
        before=copy.deepcopy(saved)
        with patch('replace_sounds.build',return_value=(fresh,[])),patch('replace_sounds.from_native'),patch('replace_sounds.check_spacing_for_scope'),patch('replace_sounds.check_native'),patch('replace_sounds.check_punchlines'),patch('replace_sounds.require_review'),patch('replace_sounds.output_record',return_value={'pending':True}):
            result,_=replace(saved,{},True)
        self.assertEqual(saved,before)
        self.assertEqual(result['tracks'][:2],saved['tracks'][:2])
        self.assertEqual(result['tracks'][2],saved['tracks'][3])
        self.assertEqual(result['materials']['audio_effects'],saved['materials']['audio_effects'])
        self.assertEqual(result['materials']['texts'],saved['materials']['texts'])
        self.assertEqual([x['id'] for x in result['materials']['audios']],['bgm','new'])

    def test_mixed_track_preserves_music_and_voice_without_rebuilding_them(self):
        music = {'material_id': 'm', 'volume': .25, 'target_timerange': {'start': 731}}
        voice = {'material_id': 'voice'}
        saved = {'tracks': [{'type': 'audio', 'id': 'mixed', 'segments': [music, {'material_id': 's'}, voice]}],
                 'materials': {'audios': [{'id': 's', 'type': 'sound'}, {'id': 'm', 'type': 'music'},
                                          {'id': 'voice', 'type': 'extract_music'}]}}
        plan = {'sounds': [{'kind': 'music', 'path': 'existing.wav'}, {'path': 'new.wav'}]}
        fresh = {'tracks': [{'type': 'audio', 'segments': [{'material_id': 'new'}]}],
                 'materials': {'audios': [{'id': 'new', 'type': 'sound'}]}}
        before = copy.deepcopy(saved)
        with patch('replace_sounds.build', return_value=(fresh, [])) as build, patch('replace_sounds.from_native'), patch('replace_sounds.check_spacing_for_scope'), patch('replace_sounds.check_native'), patch('replace_sounds.check_punchlines'), patch('replace_sounds.require_review'), patch('replace_sounds.output_record', return_value={'pending': True}):
            result, _ = replace(saved, plan, True)
        self.assertEqual(saved, before)
        self.assertEqual(build.call_args.args[1]['sounds'], [{'path': 'new.wav'}])
        self.assertEqual(result['tracks'][0], {'type': 'audio', 'id': 'mixed', 'segments': [music, voice]})
        self.assertEqual(result['tracks'][1], fresh['tracks'][0])
        self.assertEqual([item['id'] for item in result['materials']['audios']], ['m', 'voice', 'new'])
