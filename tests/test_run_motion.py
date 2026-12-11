import json,unittest
from pathlib import Path
from bladegame import motion
from bladegame.motion import sample_frame
from bladegame.config import ATTACKS,BODY_GAP,ENEMIES,MOVE_SPEED,RUN_ATTACK_BRAKE
from bladegame.core import Game,Controls,Enemy


class RunMotionTests(unittest.TestCase):
    def test_stop_uses_a_short_brake_pose_without_delaying_a_jump(self):
        g=Game(1);g.start();p=g.player
        g.enemies=[Enemy(99,'sword',1000,state='recovery',timer=99)]
        for _ in range(21):g.tick(1/60,Controls(move=1))
        before=p.x
        g.tick(1/60)
        self.assertEqual(p.x,before)
        self.assertGreater(p.brake_left,0.)
        g.tick(1/60,Controls(jump=True))
        self.assertFalse(p.grounded)
        self.assertEqual(p.brake_left,0.)

    def test_blocked_movement_does_not_run_in_place(self):
        g=Game(1);g.start();p=g.player
        g.enemies=[Enemy(99,'sword',1000,state='recovery',timer=99)]
        for face,x in ((-1,40),(1,g.stage['width']-40)):
            p.x=x;p.run_time=.2
            g.tick(1/60,Controls(move=face))
            self.assertEqual(p.x,x)
            self.assertFalse(p.moving)
            self.assertEqual(p.run_time,0.)

    def test_fatal_fall_shifts_from_recoil_to_the_grounded_collapse_pose(self):
        self.assertEqual(motion.falling_death_pose(180.),('hurt',.065,0.))
        name,seconds,tilt=motion.falling_death_pose(-460.)
        self.assertEqual((name,seconds),('death',.19))
        self.assertLess(tilt,0.)

    def test_duel_sprite_roles_stay_bound_to_the_combat_events(self):
        role=motion.duel_player_pose
        self.assertEqual(role('run',.02,0.,False),('hero','push'))
        self.assertEqual(role('run',.18,0.,False),('run','near_pass'))
        self.assertEqual(role('run',.37,0.,False),('run','far_contact'))
        self.assertEqual(role('parry',.01,0.,False),('hero','ready'))
        self.assertEqual(role('parry',.1,.22,False),('hero','contact'))
        self.assertEqual(role('parry',.16,.15,False),('hero','shove'))
        self.assertEqual(role('attack',.2,0.,True),('hero','attack'))

    def test_duel_blades_cross_on_the_opening_parry_in_both_directions(self):
        from bladegame.render import Renderer
        atlas=Path(__file__).resolve().parents[1]/'assets/player/duel-poses.json'
        renderer=Renderer.__new__(Renderer)
        renderer.duel_atlases=json.loads(atlas.read_text('utf-8'))
        for face in (1,-1):
            hero=renderer.duel_blade('hero','contact',face*539,112,face,148)
            guard=renderer.duel_blade('enemy','recoil',face*603,112,-face,144)
            point=motion.blade_intersection(hero,guard)
            self.assertIsNotNone(point)
            self.assertAlmostEqual(point[0]*face,578.,delta=1.)
            self.assertAlmostEqual(point[1],241.,delta=2.)
        self.assertIsNone(motion.blade_intersection(((0,0),(0,2)),((1,1),(4,1))))

    def test_full_body_run_frames_keep_timing_and_weapon(self):
        root=Path(__file__).resolve().parents[1]/'assets/player'
        data=json.loads((root/'animations.json').read_text('utf-8'))['animations']['run']
        self.assertTrue(data['integratedWeapon'])
        self.assertTrue(data['loop'])
        self.assertEqual(len({tuple(f['rect']) for f in data['frames']}),8)
        for f in data['frames']:
            x,y,w,h=f['rect']
            self.assertTrue(0<=x<x+w<=data['size'][0] and 0<=y<y+h<=data['size'][1])
            self.assertTrue(0<=f['anchor'][1]<=h)
        elapsed=0.
        for i,frame in enumerate(data['frames']):
            self.assertEqual(sample_frame(data,elapsed+.001)[0],i)
            elapsed+=frame['durationMs']/1000
        contacts=data['footContacts']
        self.assertEqual([f['foot'] for f in contacts],['near','far'])
        self.assertEqual([sum(f['durationMs'] for f in data['frames'][:c['frame']]) for c in contacts],[0,280])
        self.assertAlmostEqual(elapsed,.56)
        self.assertEqual(sample_frame(data,.56)[0],0)
        self.assertTrue((root/data['file']).is_file())
        self.assertEqual(motion.run_footfall_clock(data)[1],(0.,.28))

    def test_support_cancels_world_motion_until_toe_off(self):
        for phase in (0.,.25,.5,.7):
            shift,body_drop,lift=motion.run_contact(phase, MOVE_SPEED*.145)
            self.assertAlmostEqual(shift, -MOVE_SPEED*.145*phase)
            self.assertEqual(lift,0.)
        shift,body_drop,lift=motion.run_contact(1., MOVE_SPEED*.145)
        self.assertAlmostEqual(shift,0.)
        self.assertGreater(lift,0.)

    def test_live_gait_alternates_world_plants_and_leaves_only_short_flight(self):
        contact_frames=[]
        for tick in range(112):
            time=tick*.005
            feet=motion.run_feet(time,MOVE_SPEED)
            contact_frames.append(tuple(index for index,(_,y,_) in enumerate(feet) if y==0.))
        self.assertEqual(contact_frames[0],(0,))
        self.assertEqual(contact_frames[56],(1,))
        self.assertLessEqual(contact_frames.count(()),12)
        for foot,begin in ((0,0.),(1,.28)):
            planted=[motion.run_feet(begin+n*.01,MOVE_SPEED)[foot][0]+MOVE_SPEED*n*.01 for n in range(24)]
            self.assertLess(max(planted)-min(planted),1e-6)

    def test_enemy_walk_only_settles_in_neutral_and_uses_actual_motion_direction(self):
        game=Game(1);game.start()
        guard,=game.living
        guard.state='approach';guard.x=600;game.player.x=460
        game.attack_owner=99
        game._update_enemy(guard,1/60)
        self.assertTrue(guard.moving)
        self.assertEqual(guard.walk_direction,1)
        self.assertAlmostEqual(guard.walk_start,1/60)
        game.player.x=guard.x-25
        game._update_enemy(guard,1/60)
        self.assertTrue(guard.moving)
        self.assertEqual(guard.walk_direction,-1)
        self.assertAlmostEqual(guard.walk_start,1/60)
        game.player.x=guard.x-(BODY_GAP+ENEMIES['sword']['stop'])/2
        game._update_enemy(guard,1/60)
        self.assertFalse(guard.moving)
        self.assertGreater(guard.walk_settle,0.)
        self.assertEqual(guard.walk_start,0.)
        guard.state='windup'
        game._update_enemy(guard,1/60)
        self.assertEqual(guard.walk_settle,0.)

    def test_alternating_steps_land_at_similar_offsets(self):
        root=Path(__file__).resolve().parents[1]/'assets/player'
        run=json.loads((root/'animations.json').read_text('utf-8'))['animations']['run']
        scale=148/run['referenceBodyHeight']
        poses=[run['frames'][c['frame']] for c in run['footContacts']]
        soles=[(f['plantX']-f['anchor'][0])*scale for f in poses]
        self.assertTrue(all(0.<x<55. for x in soles))
        self.assertLess(abs(soles[0]-soles[1]),8.)

    def test_run_attack_transition_keeps_the_front_sole_and_the_impact_frame(self):
        root=Path(__file__).resolve().parents[1]/'assets/player'
        animations=json.loads((root/'animations.json').read_text('utf-8'))['animations']
        soles=[(pose['plantX']-pose['anchor'][0])*148/animations[name]['referenceBodyHeight']
               for name in ('brake','run-ready') for pose in animations[name]['frames']]
        self.assertLess(max(soles)-min(soles),.1)
        entry=RUN_ATTACK_BRAKE+sum(f['durationMs'] for f in animations['run-ready']['frames'])/1000
        impact=ATTACKS[0]['impact']
        self.assertLess(entry,impact)
        timing=motion.attack_pose_time(animations['attack'],impact,0,entry)
        self.assertEqual(timing,motion.attack_pose_time(animations['attack'],impact,0))

    def test_landing_squash_curve(self):
        from bladegame.motion import landing_squash
        self.assertEqual(landing_squash(.1,.1),(1.08,.90))
        self.assertEqual(landing_squash(0.,.1),(1.,1.))
        sx,sy=landing_squash(.05,.1)
        self.assertAlmostEqual(sx,1.04);self.assertAlmostEqual(sy,.95)

    def test_shadow_peak_opacity(self):
        from bladegame import config as C
        self.assertEqual(C.SHADOW_OPACITY,150)

    def test_landing_pose_time_is_shared_constant(self):
        from bladegame import config as C
        g=Game(1);g.start();p=g.player
        g.enemies=[Enemy(99,'sword',1000,state='recovery',timer=99)]
        g.tick(1/120,Controls(jump=True))
        for _ in range(400):
            g.tick(1/120,Controls())
            if p.landing_left>0:break
        self.assertGreater(p.landing_left,C.LANDING_POSE-1/60)

if __name__=='__main__':unittest.main()
