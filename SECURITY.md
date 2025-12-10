# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please:

1. **Do NOT** open a public issue
2. Email the maintainers directly (or use GitHub Security Advisories)
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will respond within 48 hours and work with you to address the issue.

## Security Considerations

### API Keys and Credentials
- Never commit `.env` files
- Use environment variables for sensitive data
- Rotate credentials regularly

### Video Processing
- This tool processes user-provided YouTube URLs
- Validate all inputs
- Be cautious with untrusted video sources

### Dependencies
- Keep dependencies updated
- Review security advisories for:
  - yt-dlp
  - FFmpeg
  - OpenAI Whisper
  - FastAPI

### Network Security
- Redis should not be exposed to the internet
- Use authentication for Redis in production
- Consider rate limiting for the API

## Best Practices

1. **Run in isolated environment** (Docker recommended)
2. **Use HTTPS** in production
3. **Implement authentication** if exposing publicly
4. **Monitor resource usage** (disk space, CPU, memory)
5. **Set job timeouts** to prevent abuse
