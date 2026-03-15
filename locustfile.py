from locust import HttpUser, task, between


class ShortenerUser(HttpUser):
    wait_time = between(1, 2)

    @task
    def create_link(self):
        self.client.post(
            "/links/shorten",
            json={
                "original_url": "https://loadtest.com",
                "custom_alias": None,
                "expires_at": None
            }
        )

    @task
    def health(self):
        self.client.get("/health")