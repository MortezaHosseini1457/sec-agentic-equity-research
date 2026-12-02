# Deploy to Streamlit Community Cloud

1. Sign in to Streamlit Community Cloud with the GitHub account that administers this repository.
2. Select **Create app**, choose the existing GitHub repository, and set the branch to `main` and the entry point to `app.py`.
3. Open **Advanced settings**, choose Python **3.11**, and paste the following settings into **Secrets**. Replace the SEC contact with your own and keep the values in the dashboard.

   ```toml
   SEC_IDENTITY = "Your Name you@example.com"
   EMBEDDING_DEVICE = "cpu"
   EMBEDDING_BATCH_SIZE = "4"
   MAX_CONCURRENT_COMPANIES = "1"
   OMP_NUM_THREADS = "1"
   MKL_NUM_THREADS = "1"
   TOKENIZERS_PARALLELISM = "false"
   ```

   Add a top-level `DAHL_API_KEY` entry in Streamlit Secrets if the hosted app should generate narrative answers. A public deployment can expose the owner’s API allowance to visitor traffic. Leave the key unset for a public preview with deterministic financial research and ranked filing excerpts.

4. Deploy and wait for the build to finish. Open the public URL and check that Overview loads. In Research Chat, select AAPL and ask “Latest annual revenue?” to verify a response with an SEC source. Verify the app from a signed-out browser before sharing the URL.

BGE loads on the first narrative request. Smaller embedding batches and serialized comparison branches limit concurrent work. The free instance may sleep or hit resource limits during filing ingestion. Local SQLite cache contents may disappear when the instance is rebuilt. Revenue questions use the structured path and avoid loading embeddings.

[Official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

The model defaults to `zai-org/GLM-5.3-Flash` via Dahl. If an existing Cloud secret named `LLM_MODEL` overrides the default, update it to this model ID.
