import unittest
from bladegame import config as C
from bladegame.core import Game


def clear_stage(game):
    game.wave_index=len(game.stage['waves'])-1;game.enemies=[]
    game._check_progress(C.CLEAR_WAIT)


class OverhaulRewardTests(unittest.TestCase):
    def test_cliff_leads_straight_from_style_to_the_mountain(self):
        g=Game(5);g.start()
        self.assertFalse(g.route)
        clear_stage(g)
        self.assertEqual(g.choices,list(C.STYLES))
        self.assertTrue(g.choose(1))
        self.assertEqual((g.stage_index,g.state,g.stage['name']),(1,'playing','산길'))

    def test_offer_is_two_augments_from_different_lines_and_one_big_power(self):
        for seed in range(40):
            g=Game(seed);g.start();g.player.style='moon';g._enter_stage(1);clear_stage(g)
            first,second,big=g.choices
            self.assertIn(first,C.REWARD_AUGMENTS);self.assertIn(second,C.REWARD_AUGMENTS)
            self.assertNotEqual(C.REWARD_LINE_OF[first],C.REWARD_LINE_OF[second])
            self.assertTrue(any(big in keys for keys in C.REWARD_BIG.values()))

    def test_rejected_augments_stay_out_of_new_offers(self):
        # vault: user found it dull (2026-12-02); stomp: 0 hits in 12 landings. counter costs health on parry.
        for key in ('vault','stomp','counter'):self.assertNotIn(key,C.REWARD_AUGMENTS)

    def test_echo_and_wake_never_meet(self):
        for seed in range(60):
            g=Game(seed);g.start();g.player.style='chain';g.player.augments.add('echo');g._enter_stage(1);clear_stage(g)
            self.assertNotIn('skill_wake',g.choices)
            g=Game(seed);g.start();g.player.style='chain';g.player.augments.add('skill_wake');g._enter_stage(2);clear_stage(g)
            self.assertNotIn('echo',g.choices)

    def test_new_enemy_kinds_first_appear_alone(self):
        for duel in ('drop_spear','floodguard'):
            first=next((stage,e) for stage in C.STAGES for e in stage['encounters'] if e.get('duel')==duel)
            self.assertEqual(len(first[1]['positions']),1,duel)

    def test_big_power_kinds_are_never_offered_twice(self):
        g=Game(9);g.start();g.player.style='blood'
        for stage in (1,2,3):
            g._enter_stage(stage);clear_stage(g)
            big=g.choices[2]
            kind=next(kind for kind,keys in C.REWARD_BIG.items() if big in keys)
            self.assertTrue(g.choose(2))
            self.assertEqual(g.stage_index,stage+1)
            owned={'prism':g.player.prism,'form':g.player.form,'skill':g.player.augments&set(C.SKILLS)}
            self.assertTrue(owned[kind])
        kinds={next(k for k,keys in C.REWARD_BIG.items() if key in keys)
               for key in (g.player.prism,g.player.form,*(g.player.augments&set(C.SKILLS)))}
        self.assertEqual(kinds,set(C.REWARD_BIG))

    def test_stages_have_their_own_spatial_theme(self):
        mountain,court,hall=C.STAGES[1],C.STAGES[2],C.STAGES[3]
        self.assertGreater(max(top for _,top,_ in mountain['platforms']),270)
        self.assertTrue(any('perches' in e for e in mountain['encounters']))
        self.assertTrue(any(len(e['positions'])>=3 and min(e['positions'])<e['trigger'] for e in court['encounters']))
        self.assertEqual([e.get('duel') for e in hall['encounters']][-1],'sentinel')
        for stage in C.STAGES:
            self.assertEqual(len(stage['waves']),len(stage['encounters']))
            for wave,encounter in zip(stage['waves'],stage['encounters']):
                self.assertEqual(len(wave),len(encounter['positions']))
                for index in encounter.get('perches',{}).values():self.assertLess(index,len(stage['platforms']))
            triggers=[e['trigger'] for e in stage['encounters']]
            self.assertEqual(triggers,sorted(triggers))
            self.assertLess(max(x for e in stage['encounters'] for x in e['positions']),stage['width']-60)


if __name__=='__main__':unittest.main()
