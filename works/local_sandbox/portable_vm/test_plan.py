import unittest
from .plan import offline_argv

class OfflinePlanTests(unittest.TestCase):
    def setUp(self):
        self.argv = offline_argv()
    def values(self, flag):
        return [self.argv[i+1] for i,x in enumerate(self.argv) if x==flag]
    def test_network_off(self):
        self.assertEqual(self.values("-nic"), ["none"])
    def test_no_shared_host_boundary(self):
        for f in ("-virtfs","-fsdev","-net","-netdev","-qmp","-usb","-chardev","-spice","-vnc","-incoming"):
            self.assertNotIn(f,self.argv)
    def test_headless_monitor(self):
        self.assertEqual(self.values("-monitor"),["none"])
        self.assertEqual(self.values("-display"),["none"])
        self.assertIn("-nodefaults",self.argv)
        self.assertIn("-no-user-config",self.argv)
    def test_fixed_limits(self):
        self.assertEqual(self.values("-smp"),["2"])
        self.assertEqual(self.values("-m"),["2048"])
    def test_separate_overlay_seed(self):
        drives=self.values("-drive")
        self.assertEqual(len(drives),2)
        self.assertTrue(drives[0].startswith("file=WORKLOAD_NEW.qcow2,"))
        self.assertIn("readonly=on",drives[1])
    def test_unresolved_placeholder_is_intentional(self):
        self.assertIn("VERIFIED_GUEST_ROOT_UUID",self.values("-append")[0])
    def test_no_previous_service(self):
        self.assertIn("systemd.mask=am-pilot.service",self.values("-append")[0])
    def test_separate_logs(self):
        self.assertEqual(self.values("-serial"),["file:console.log","file:evidence.log"])

if __name__=="__main__":
    unittest.main()
