"""Normal two-member integration test against an owner-configured LOCAL Supabase.
No credentials are printed; use only disposable test instances.
"""
import json
import os
import unittest
import urllib.request
import urllib.error

URL = os.getenv("SPA_LOCAL_URL", "")
KEY = os.getenv("SPA_LOCAL_KEY", "")

def call(path, token="", data=None, method="GET"):
    headers = {"apikey": KEY, "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(URL + path, None if data is None else json.dumps(data).encode(), headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        return exc.code, None

@unittest.skipUnless(URL and KEY, "Local Supabase configuration required")
class RoomIntegration(unittest.TestCase):
    def test_two_members_sync_and_resume(self):
        def signup():
            code, result = call("/auth/v1/signup", data={}, method="POST")
            self.assertEqual(code, 200)
            return result
        a, b, c = signup(), signup(), signup()
        ta, tb, tc = (x["access_token"] for x in (a,b,c))
        code, room = call("/rest/v1/rpc/create_room", ta, {}, "POST")
        self.assertEqual(code, 200)
        self.assertEqual(call("/rest/v1/rpc/join_room", tb, {"target":room}, "POST")[0], 200)
        path = "/rest/v1/room_members?room_id=eq." + room
        self.assertEqual(call(path, tc), (200, []))
        own = path + "&user_id=eq." + a["user"]["id"]
        self.assertEqual(call(own, ta, {"outfit":2, "x":0.4}, "PATCH")[0], 204)
        code, rows = call(path, tb)
        self.assertEqual(code, 200)
        self.assertEqual(len(rows), 2)
        self.assertEqual(next(r for r in rows if r["user_id"] == a["user"]["id"])["outfit"], 2)
        code, renewed = call("/auth/v1/token?grant_type=refresh_token", data={"refresh_token":b["refresh_token"]}, method="POST")
        self.assertEqual(code, 200)
        self.assertEqual(len(call(path, renewed["access_token"])[1]), 2)
        self.assertNotEqual(call("/rest/v1/rpc/join_room", tc, {"target":room}, "POST")[0], 200)

if __name__ == "__main__":
    unittest.main()
