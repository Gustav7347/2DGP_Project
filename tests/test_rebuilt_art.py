"""Generated art must be reachable through gameplay's rendered poses."""
import json
from pathlib import Path
import unittest

from bladegame.core import Enemy, Game
from bladegame.motion import rebuilt_enemy_pose, sample_frame
from bladegame.render import Renderer


class RebuiltArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assets=Path(__file__).resolve().parents[1]/'assets'
        cls.hero=json.loads((assets/'player/animations.json').read_text('utf-8'))['animations']
        cls.air=json.loads((assets/'player/air-cuts.json').read_text('utf-8'))
        cls.clips=json.loads((assets/'enemies/rebuilt-animations.json').read_text('utf-8'))
        cls.fx=json.loads((assets/'fx/rebuilt-combat.json').read_text('utf-8'))

    def test_replacement_clips_select_eight_unique_frames_at_gameplay_timings(self):
        from bladegame.config import ATTACKS

        run=self.hero['run']
        enemy_names=('sword-walk','spear-walk','sentinel-walk','floodguard-walk','boss-walk',
                     'spear-drop','spear-sweep','sentinel-rush','sentinel-sweep','floodguard-sweep',
                     'boss-rush','boss-secondcut','boss-sweep','boss-thrust')
        for clip in [run,*self.air.values(),*(self.clips['rebuilt-'+name] for name in enemy_names)]:
            self.assertIn('-v13',clip['file'])
            self.assertEqual(len({tuple(frame['rect']) for frame in clip['frames']}),8)
            elapsed=0
            for index,frame in enumerate(clip['frames']):
                self.assertEqual(sample_frame(clip,(elapsed+1)/1000)[0],index)
                elapsed+=frame['durationMs']
            self.assertEqual(elapsed,clip['durationMs'])
        for index,attack in enumerate(ATTACKS,1):
            clip=self.air[f'air-cut-{index}']
            self.assertEqual(clip['impactTimeMs'],round(attack['impact']*1000))
            self.assertEqual(sample_frame(clip,attack['impact']+1e-7)[0],clip['impactFrame'])
            self.assertIn('tip',clip['frames'][clip['impactFrame']])

    def test_attack_pose_starts_at_the_authored_impact_for_each_pattern(self):
        cases=[
            ('sword','lesson','slash',0,1,'sword-chop'),
            ('spear','drop_spear','drop',0,1,'spear-drop'),
            ('spear','brace_sweep','sweep',0,1,'spear-sweep'),
            ('spear','','thrust',0,1,'spear-thrust'),
            ('sword','sentinel','combo',0,1,'sentinel-chop'),
            ('sword','sentinel','combo',1,1,'sentinel-rising'),
            ('sword','sentinel','rush_sweep',0,1,'sentinel-rush'),
            ('sword','sentinel','rush_sweep',1,1,'sentinel-sweep'),
            ('spear','floodguard','sweep_thrust',0,1,'floodguard-sweep'),
            ('spear','floodguard','sweep_thrust',1,1,'floodguard-thrust'),
            ('boss','','combo',0,1,'boss-chop'),
            ('boss','','combo',1,2,'boss-secondcut'),
            ('boss','','pierce_sweep',1,2,'boss-sweep'),
            ('boss','','rush',0,2,'boss-rush'),
            ('boss','','return_thrust',1,2,'boss-return-thrust'),
        ]
        for kind,duel,pattern,combo,phase,name in cases:
            with self.subTest(name=name):
                game=Game(52)
                game.start()
                enemy=Enemy(20,kind,500,duel=duel,pattern=pattern,combo_index=combo,phase=phase)
                game._windup(enemy,followup=combo>0)
                renderer=Renderer.__new__(Renderer)
                renderer.rebuilt_enemies=self.clips
                key,index=renderer.visible_enemy_pose(enemy)
                self.assertEqual(key,'rebuilt-boss-retreat' if enemy.returning_thrust else 'rebuilt-'+name)
                enemy.state,enemy.elapsed='active',0.
                key,index=renderer.visible_enemy_pose(enemy)
                self.assertEqual((key,index),('rebuilt-'+name,self.clips['rebuilt-'+name]['impactFrame']))

    def test_five_enemy_families_use_rebuilt_poses_for_common_states(self):
        for kind,duel,role in [('sword','lesson','sword'),('spear','','spear'),
                               ('sword','sentinel','sentinel'),('spear','floodguard','floodguard'),
                               ('boss','','boss')]:
            enemy=Enemy(1,kind,450,duel=duel)
            for state,elapsed,hp,moving,action in [
                    ('approach',0,40,False,'idle'),('approach',0,40,True,'walk'),
                    ('approach',0,40,False,'stop'),('guard',.1,40,False,'guard'),
                    ('dead',.3,0,False,'death')]:
                enemy.state,enemy.elapsed,enemy.hp,enemy.moving=state,elapsed,hp,moving
                enemy.walk_settle=.1 if action=='stop' else 0.
                self.assertEqual(rebuilt_enemy_pose(enemy,self.clips)[0],f'rebuilt-{role}-{action}')
        self.assertEqual(len(self.clips),54)

    def test_effects_are_sampleable_one_shots(self):
        self.assertEqual(set(self.fx),{'slash','low','thrust','parry','hit','landing','phase'})
        for effect in self.fx.values():
            self.assertFalse(effect['loop'])
            self.assertEqual(sample_frame(effect,0.)[0],0)
            self.assertEqual(sample_frame(effect,effect['durationMs']/1000)[0],len(effect['frames'])-1)


class RedrawnContactTickTests(unittest.TestCase):
    def test_redrawn_parried_clip_is_shown_on_the_contact_tick(self):
        assets=Path(__file__).resolve().parents[1]/'assets'
        clips=json.loads((assets/'enemies/rebuilt-animations.json').read_text('utf-8'))
        for kind,duel,family in [('sword','lesson','sword'),('boss','','boss')]:
            with self.subTest(family=family):
                enemy=Enemy(1,kind,450,duel=duel)
                enemy.deflect_left=.22
                renderer=Renderer.__new__(Renderer)
                renderer.rebuilt_enemies=dict(clips)
                legacy=renderer.visible_enemy_pose(enemy)
                self.assertFalse(legacy[0].startswith('rebuilt-'),'legacy art keeps the calibrated contact pose')
                renderer.rebuilt_enemies['rebuilt-'+family+'-parried']=dict(clips['rebuilt-'+family+'-parried'],redrawn=True)
                self.assertEqual(renderer.visible_enemy_pose(enemy),('rebuilt-'+family+'-parried',0))
