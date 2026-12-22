import unittest
from unittest import mock

import requests

from movie_analytics import ingestion

KEY = "not-a-real-key"


def reply(status, payload=None, headers=None):
    return mock.Mock(ok=status < 400, status_code=status, headers=headers or {}, json=lambda: payload)


class TmdbGetTests(unittest.TestCase):
    def call(self, *replies, key=KEY):
        with (
            mock.patch.object(ingestion.requests, "get", side_effect=list(replies)) as get,
            mock.patch.object(ingestion.time, "sleep") as sleep,
        ):
            try:
                result = ingestion.tmdb_get("/movie/1", key, {"page": 1})
            except ingestion.TmdbError as exc:
                result = exc
        return result, get, [call.args[0] for call in sleep.call_args_list]

    def test_a_rate_limit_waits_as_long_as_tmdb_asks(self):
        result, get, waits = self.call(reply(429, headers={"Retry-After": "7"}), reply(200, {"id": 1}))
        self.assertEqual((result, get.call_count, waits), ({"id": 1}, 2, [7.0]))

    def test_server_errors_and_lost_connections_are_tried_again(self):
        lost = requests.ConnectionError(f"https://api.themoviedb.org/3/movie/1?api_key={KEY}")
        result, _, waits = self.call(reply(503), lost, requests.Timeout(), reply(200, {"id": 1}))
        self.assertEqual((result, waits), ({"id": 1}, [1.0, 2.0, 4.0]))

    def test_it_gives_up_and_the_error_does_not_show_the_key(self):
        lost = requests.ConnectionError(f"https://api.themoviedb.org/3/movie/1?api_key={KEY}")
        result, get, _ = self.call(*[lost] * ingestion.MAX_ATTEMPTS)
        self.assertIsInstance(result, ingestion.TmdbError)
        self.assertEqual(get.call_count, ingestion.MAX_ATTEMPTS)
        self.assertNotIn(KEY, str(result))
        self.assertIsNone(result.__context__)

    def test_a_wrong_key_is_not_tried_again(self):
        result, get, waits = self.call(reply(401))
        self.assertIn("HTTP 401", str(result))
        self.assertEqual((get.call_count, waits), (1, []))

    def test_a_read_access_token_goes_in_the_header(self):
        _, get, _ = self.call(reply(200, {}), key="eyJ-not-a-real-token")
        self.assertEqual(get.call_args.kwargs["headers"], {"Authorization": "Bearer eyJ-not-a-real-token"})
        self.assertEqual(get.call_args.kwargs["params"], {"page": 1})


if __name__ == "__main__":
    unittest.main()
