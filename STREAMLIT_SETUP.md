# Streamlit Cloud Setup Instructions

## Required API Keys

This application requires API keys for AI-powered drawing analysis:

### 1. OpenAI API Key (Recommended)
- Sign up at: https://platform.openai.com/
- Navigate to API Keys section
- Create a new API key
- Copy the key (starts with `sk-`)

### 2. Anthropic API Key (Optional)
- Sign up at: https://console.anthropic.com/
- Navigate to API Keys
- Create a new API key
- Copy the key

## Setting Up Secrets in Streamlit Cloud

1. **Go to Streamlit Cloud Dashboard**
   - Visit: https://share.streamlit.io/
   - Select your deployed app

2. **Open App Settings**
   - Click the 3-dot menu (⋮) on your app
   - Select "Settings"

3. **Add Secrets**
   - Click on "Secrets" in the left sidebar
   - Paste the following configuration:

```toml
# OpenAI Configuration (Required for AI analysis)
OPENAI_API_KEY = "sk-your-actual-openai-key-here"

# Anthropic Configuration (Optional alternative)
ANTHROPIC_API_KEY = "sk-ant-your-actual-anthropic-key-here"
```

4. **Save**
   - Click "Save"
   - The app will automatically redeploy with the new secrets

## Verifying Setup

After adding the secrets:
1. Upload a technical drawing (PDF or image)
2. Check the "2D Analysis" tab
3. You should see AI-extracted dimensions and specifications
4. If you see "AI Analysis Error: AI client not available", double-check your API keys

## Troubleshooting

### "AI client not available" Error
- Verify API key is correctly pasted in Streamlit secrets
- Check for extra spaces or quotes
- Ensure key starts with `sk-` for OpenAI or `sk-ant-` for Anthropic
- Make sure you have billing enabled on your OpenAI/Anthropic account

### PDF Display Issues
- Should be fixed with poppler-utils installation
- If still failing, check Streamlit Cloud logs

### Deployment Issues
- Check the build logs in Streamlit Cloud
- Ensure all system packages are installing correctly
- Verify requirements.txt is up to date

## Cost Estimates

### OpenAI (GPT-4 Vision)
- ~$0.01-0.03 per drawing analysis
- Recommended for production use

### Anthropic (Claude)
- Similar pricing to OpenAI
- Alternative if OpenAI is unavailable

## Local Development

For local testing, create a `.env` file in the project root:

```bash
OPENAI_API_KEY=sk-your-key-here
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Then run:
```bash
streamlit run app.py
```

