from locust import HttpUser, task, between

class YouTubeNewsletterUser(HttpUser):
    wait_time = between(1, 3)  # simulate user think time

    @task(3)
    def run_workflow(self):
        """POST /run-workflow"""
        payload = {"subdomains": ["ai", "nlp", "machine-learning"]}
        self.client.post("/run-workflow", json=payload)

    @task(2)
    def run_summary_workflow(self):
        """POST /summary-workflow"""
        payload = {"video_id": "abc123"}
        self.client.post("/summary-workflow", json=payload)

    @task(1)
    def health_check(self):
        """GET /health"""
        self.client.get("/health")
