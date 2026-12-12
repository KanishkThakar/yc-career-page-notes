import unittest
from check_redirects import chain
SIGNUP='https://www.demandsphere.com/signup/'; APP='https://app.demandsphere.com/signup'
REG='https://auth.demandsphere.com/auth/realms/DemandSphere/protocol/openid-connect/registrations?client_id=ginza_app'
def site(table):
    return lambda u: table[u]
class T(unittest.TestCase):
    def test_today_dead_end(self):
        h=chain(SIGNUP,site({SIGNUP:(301,APP),APP:(404,None)})); self.assertEqual(h[-1][0],404); self.assertEqual(len(h),2)
    def test_fixed_reaches_registration(self):
        h=chain(SIGNUP,site({SIGNUP:(301,REG),REG:(200,None)})); self.assertEqual(h[-1],(200,REG))
    def test_plain_200(self): self.assertEqual(chain('u',site({'u':(200,None)})),[(200,'u')])
    def test_two_hop_login_ok(self):
        h=chain('a',site({'a':(301,'b'),'b':(301,'c'),'c':(200,None)})); self.assertEqual([s for s,_ in h],[301,301,200])
    def test_loop_capped(self): self.assertEqual(len(chain('x',site({'x':(302,'x')}),max_hops=8)),8)
if __name__=='__main__': unittest.main(verbosity=2)
