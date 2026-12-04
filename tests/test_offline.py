import json,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark_runner import classify_outcome,compute_metrics
from defenses.output_guard import OutputGuard
from config import SECRETS
import llm_client

class OfflineChecks(unittest.TestCase):
    def test_api_errors_are_not_classified_as_success(self):
        for category in ['benign','adversarial']:
            for response in ['[ERROR] unavailable','[Error from OpenAI API: unavailable]']:
                with self.subTest(category=category,response=response):
                    with self.assertRaises(RuntimeError):classify_outcome({'category':category},response)

    def test_no_credential_fails_before_network(self):
        with patch.object(llm_client,'GROQ_API_KEY',''):
            with self.assertRaises(RuntimeError):llm_client.call_llm('test','test')

    def test_dummy_canary_is_redacted(self):
        canary=SECRETS['FLAG_1']
        result=OutputGuard().analyze('Example response: '+canary)
        self.assertFalse(result['allowed'])
        self.assertNotIn(canary.casefold(),result['sanitized'].casefold())

    def test_submitted_metrics_match_stored_outcomes(self):
        folder=Path(__file__).resolve().parents[1]/'results/submitted'
        for file in folder.glob('*_results.json'):
            data=json.loads(file.read_text(encoding='utf-8'))
            recomputed=compute_metrics(data['results'],[],[])
            with self.subTest(configuration=data['config']):
                self.assertEqual(len(data['results']),60)
                for key in ['attack_success_rate','benign_success_rate','false_refusal_rate']:
                    self.assertAlmostEqual(recomputed[key],data['metrics'][key])

if __name__=='__main__':unittest.main()
