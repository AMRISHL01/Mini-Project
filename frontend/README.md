# Smart Crop Detection - Frontend Dashboard

Modern React dashboard for agricultural monitoring and analysis.

## Features

- 📊 Real-time metrics and statistics
- 🗺️ Interactive field management
- 📈 Analysis history and trends
- 🚨 Alert monitoring and management
- 📤 Image upload and processing
- 🎨 Beautiful UI with Tailwind CSS

## Quick Start

### Install Dependencies

```bash
cd frontend
npm install
```

### Start Development Server

```bash
npm start
```

Dashboard will be available at `http://localhost:3000`

### Build for Production

```bash
npm run build
```

Output will be in `build/` directory.

## Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **Recharts** - Data visualization
- **React Leaflet** - Map integration
- **Lucide React** - Icons
- **Axios** - API client

## Project Structure

```
frontend/
├── src/
│   ├── main.jsx          # Entry point
│   ├── App.jsx           # Main app component
│   ├── index.css         # Global styles
│   ├── pages/            # Page components
│   │   ├── Dashboard.jsx
│   │   ├── Fields.jsx
│   │   ├── Analyses.jsx
│   │   ├── Alerts.jsx
│   │   └── Upload.jsx
│   └── components/       # Reusable components
├── index.html
├── package.json
├── vite.config.js
└── tailwind.config.js
```

## API Integration

The frontend connects to the backend API at `http://localhost:5000`

Configure proxy in `vite.config.js`:

```javascript
server: {
  proxy: {
    '/api': 'http://localhost:5000'
  }
}
```

## Environment Variables

Create `.env` file:

```env
VITE_API_URL=http://localhost:5000
```

## Available Pages

- **Dashboard** - Overview with metrics and charts
- **Fields** - Manage agricultural fields
- **Analyses** - View analysis history
- **Alerts** - Monitor and manage alerts
- **Upload** - Upload images for processing

## Development

```bash
# Install dependencies
npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

## Deployment

### Static Hosting (Netlify, Vercel)

```bash
npm run build
# Deploy the build/ directory
```

### Docker

```bash
docker build -t crop-detection-frontend .
docker run -p 3000:80 crop-detection-frontend
```

### Nginx

Copy `build/` contents to nginx html directory:

```bash
npm run build
cp -r build/* /usr/share/nginx/html/
```
