# Contributing to yt-tksub

Thank you for your interest in contributing! 🎉

## How to Contribute

### Reporting Bugs

If you find a bug, please open an issue with:
- Clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- Your environment (OS, Python version, FFmpeg version)

### Suggesting Features

Feature requests are welcome! Please:
- Check if the feature already exists or is planned
- Describe the use case clearly
- Explain why it would be valuable

### Pull Requests

1. **Fork the repository**
2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes**
   - Follow the existing code style
   - Add docstrings to new functions
   - Update README if needed

4. **Test your changes**
   ```bash
   # Run with a test video
   python run.py
   ```

5. **Commit with clear messages**
   ```bash
   git commit -m "Add: description of your change"
   ```

6. **Push and create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

## Development Setup

```bash
# Clone your fork
git clone https://github.com/alizaeda/yt-tksub.git
cd yt-tksub

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Start Redis
docker run -d -p 6379:6379 redis

# Run the application
python run.py
```

## Code Style

- Use clear, descriptive variable names
- Add docstrings to functions
- Keep functions focused and modular
- Comment complex logic

## Areas for Contribution

- **Translation Quality**: Improve GPT-4 prompts, add more translation providers
- **Performance**: Further optimize video processing, add batch processing
- **UI/UX**: Improve the web interface, add dark/light mode toggle
- **Testing**: Add unit tests and integration tests
- **Documentation**: Improve guides and examples, add video tutorials
- **Language Support**: Add support for more languages
- **Deployment**: Cloud deployment guides (AWS, GCP, Azure)
- **Features**: Progress persistence, job scheduling, webhook notifications

## Questions?

Feel free to open an issue for any questions!
