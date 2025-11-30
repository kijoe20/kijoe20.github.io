# Kijoe's Personal Website

A modern, responsive personal portfolio website showcasing photography, software development projects, and social media presence.

## Features

- **About Section**: Personal introduction and skills showcase
- **Social Media Links**: Connect across multiple platforms
- **Projects Portfolio**: Showcase your work and projects
- **Article/Blog System**: Write and publish articles easily
- **Responsive Design**: Works seamlessly on desktop, tablet, and mobile devices
- **Smooth Animations**: Scroll animations and smooth navigation
- **Sticky Header**: Navigation that stays accessible while scrolling

## Project Structure

```
kijoe20.github.io/
├── index.html          # Main homepage
├── articles.html       # Article listing page
├── article.html        # Individual article template
├── css/
│   └── styles.css      # All styles and responsive design
├── js/
│   └── main.js         # JavaScript functionality
├── articles/           # Article markdown files
│   └── *.md            # Individual article files
└── README.md           # This file
```

## Setup Instructions

1. **Clone the repository**

   ```bash
   git clone https://github.com/kijoe20/kijoe20.github.io.git
   cd kijoe20.github.io
   ```

2. **Open in browser**

   - Simply open `index.html` in your web browser
   - Or use a local server:

     ```bash
     # Using Python
     python -m http.server 8000

     # Using Node.js (if you have http-server installed)
     npx http-server
     ```

3. **Customize content**
   - Edit `index.html` to update your personal information
   - Modify `css/styles.css` to change colors and styling
   - Update social media links in the HTML

## How to Add Articles

### Creating a New Article

1. **Create a markdown file** in the `articles/` directory

   - Name it with a descriptive filename (e.g., `my-first-article.md`)
   - Use lowercase letters, numbers, and hyphens

2. **Add article metadata** at the top of the file:

   ```markdown
   ---
   title: "Your Article Title"
   date: "2025-01-15"
   author: "Kijoe"
   excerpt: "A brief description of your article"
   ---

   Your article content here...
   ```

3. **Write your content** using Markdown syntax:

   - Headers: `# H1`, `## H2`, `### H3`
   - Bold: `**text**`
   - Italic: `*text*`
   - Links: `[text](url)`
   - Images: `![alt](url)`
   - Code: `` `code` `` or ` ```code block``` `

4. **View your article**
   - The article will automatically appear in `articles.html`
   - Access it via: `article.html?article=your-article-filename`

### Article File Example

Create `articles/welcome.md`:

```markdown
---
title: "Welcome to My Website"
date: "2025-01-15"
author: "Kijoe"
excerpt: "A warm welcome message to visitors"
---

# Welcome!

This is my personal website where I share my thoughts, projects, and experiences.

## About This Site

I built this website to showcase my work and connect with others.

Enjoy exploring!
```

## Deployment to GitHub Pages

This repository is already set up for GitHub Pages:

1. **Push your changes** to the `main` branch

   ```bash
   git add .
   git commit -m "Update website"
   git push origin main
   ```

2. **Enable GitHub Pages** (if not already enabled):

   - Go to repository Settings → Pages
   - Select source branch: `main`
   - Select folder: `/ (root)`
   - Click Save

3. **Your site will be live** at: `https://kijoe20.github.io`

## Customization Guide

### Changing Colors

Edit `css/styles.css` and modify the CSS variables:

```css
:root {
  --primary-color: #4a89dc; /* Main brand color */
  --secondary-color: #5d9cec; /* Hover/secondary color */
  --text-color: #333; /* Main text color */
  --light-text: #666; /* Secondary text color */
  --bg-color: #fff; /* Background color */
  --section-bg: #f8f9fa; /* Section background */
  --border-color: #e1e4e8; /* Border color */
}
```

### Adding Social Media Links

In `index.html`, find the social media section and add/remove cards:

```html
<a href="YOUR_LINK" class="social-card" target="_blank">
  <img src="ICON_URL" alt="Platform Name" class="social-icon" />
  <div class="social-info">
    <h3 class="social-name">Platform Name</h3>
    <p class="social-username">@yourusername</p>
  </div>
</a>
```

### Adding Projects

In `index.html`, add project cards in the projects section:

```html
<div class="project-card">
  <img src="PROJECT_IMAGE_URL" alt="Project Name" class="project-image" />
  <div class="project-info">
    <h3 class="project-title">Project Name</h3>
    <p class="project-description">Project description here.</p>
    <div class="project-links">
      <a href="PROJECT_URL" class="project-link" target="_blank">
        <i class="fab fa-github"></i> View on GitHub
      </a>
    </div>
  </div>
</div>
```

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)
- Mobile browsers (iOS Safari, Chrome Mobile)

## Technologies Used

- **HTML5**: Semantic markup
- **CSS3**: Modern styling with CSS variables and Flexbox/Grid
- **JavaScript (Vanilla)**: No frameworks, pure JavaScript
- **Markdown**: For article content
- **Font Awesome**: Icons
- **Google Fonts**: Typography (Roboto)

## Performance Tips

- Images are lazy-loaded for better performance
- External resources use CDN for fast delivery
- Minimal JavaScript for fast page loads
- Responsive images for mobile devices

## Contributing

This is a personal website, but suggestions and feedback are welcome! Feel free to open an issue if you find any bugs or have ideas for improvements.

## License

All rights reserved. This is a personal portfolio website.

## Contact

- Email: kijoe20@gmail.com
- GitHub: [@kijoe20](https://github.com/kijoe20)
- Website: [https://kijoe20.github.io](https://kijoe20.github.io)

---

Built with ❤️ by Kijoe
