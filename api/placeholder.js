// Vercel API placeholder
// This file handles API route placeholders for the frontend deployment
// The actual backend should be deployed separately (Railway, Render, etc.)

export default function handler(req, res) {
  res.status(503).json({
    error: 'Backend service not available',
    message: 'Please deploy the FastAPI backend to Railway, Render, or another Python hosting service.',
    documentation: 'See DEPLOYMENT.md for detailed instructions',
    backend_options: [
      'Railway (recommended)',
      'Render',
      'DigitalOcean App Platform',
      'Self-hosted with Docker'
    ]
  });
}