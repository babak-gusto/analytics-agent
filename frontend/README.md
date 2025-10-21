# Analytics Agent Frontend

Next.js 15 + React 19 + TypeScript

## Installation

```bash
npm install
# or
yarn install
# or
pnpm install
```

## Configuration

Create `.env.local`:

```bash
cp .env.local.example .env.local
```

Edit if backend is on different port:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Running

### Development

```bash
npm run dev
```

Open http://localhost:3000

### Production

```bash
npm run build
npm start
```

## Project Structure

```
frontend/
├── app/
│   ├── page.tsx      # Main chat interface
│   ├── layout.tsx    # App shell
│   └── globals.css   # Global styles
├── package.json
├── tsconfig.json
└── tailwind.config.js
```

## Features

### Chat Interface

- Real-time streaming responses
- Markdown rendering with syntax highlighting
- Tool execution visualization
- Session management

### Tool Trace

- Expandable tool calls
- View parameters and results
- Success/error indicators

### Styling

- Tailwind CSS
- Responsive design
- Dark mode code blocks
- Custom scrollbars

## Development

### Adding New Components

```tsx
// components/MyComponent.tsx
export function MyComponent() {
  return <div>Hello</div>
}
```

### Styling

Uses Tailwind CSS:

```tsx
<div className="flex items-center gap-4 p-4 bg-white rounded-lg">
  ...
</div>
```

### API Integration

```tsx
const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/endpoint`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(data)
});
```

## Troubleshooting

### "Failed to fetch"

- Check backend is running
- Verify `NEXT_PUBLIC_API_URL` is correct
- Check CORS settings in backend

### Streaming Issues

- Check network tab in browser dev tools
- Verify SSE events are being received
- Look for JavaScript errors in console

### Styling Issues

- Run `npm run build` to check for errors
- Verify Tailwind classes are valid
- Check `tailwind.config.js` configuration


