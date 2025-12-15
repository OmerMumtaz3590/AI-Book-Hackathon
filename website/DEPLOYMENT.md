# Deployment Instructions for AI/Spec-Driven Book

## Deploying to Vercel

Your Docusaurus site is ready to be deployed to Vercel! Here's how to do it:

### Option 1: Deploy with Vercel CLI

1. Install the Vercel CLI:
   ```bash
   npm i -g vercel
   ```

2. Navigate to your project directory:
   ```bash
   cd website
   ```

3. Deploy the site:
   ```bash
   vercel --prod
   ```

### Option 2: Deploy via Vercel Dashboard

1. Push your code to a GitHub repository
2. Go to [https://vercel.com](https://vercel.com) and sign in
3. Click "New Project" and import your GitHub repository
4. Vercel will automatically detect it's a Docusaurus project and configure the build settings
5. Click "Deploy" and your site will be live!

### Configuration Notes

- The `vercel.json` file in the `website` directory is already configured for Docusaurus
- Build command: `npm run build`
- Output directory: `build`
- Development command: `npm start`

### Environment Variables (if needed)

If you need to add environment variables:
- `BABEL_ENV=production`
- `NODE_ENV=production`

### Custom Domain

After deployment, you can add a custom domain in the Vercel dashboard under your project settings.

Your site will be available at: `https://ai-spec-book.vercel.app` (or a similar generated URL)