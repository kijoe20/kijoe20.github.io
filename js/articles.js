/**
 * Article System
 * Handles loading, parsing, and displaying articles from markdown files
 */

// Simple markdown parser for basic syntax
const markdownParser = {
  /**
   * Parse markdown text to HTML
   * @param {string} markdown - Markdown text to parse
   * @returns {string} - HTML string
   */
  parse: function (markdown) {
    let html = markdown;

    // Parse frontmatter (metadata at the top)
    const frontmatterRegex = /^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$/;
    const frontmatterMatch = html.match(frontmatterRegex);
    let metadata = {};
    if (frontmatterMatch) {
      const frontmatterText = frontmatterMatch[1];
      const content = frontmatterMatch[2];
      
      // Parse YAML-like frontmatter
      frontmatterText.split('\n').forEach(line => {
        const match = line.match(/^(\w+):\s*["']?(.*?)["']?$/);
        if (match) {
          metadata[match[1]] = match[2];
        }
      });
      
      html = content;
    }

    // Headers
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');

    // Bold
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/__(.*?)__/g, '<strong>$1</strong>');

    // Italic
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
    html = html.replace(/_(.*?)_/g, '<em>$1</em>');

    // Links
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');

    // Images
    html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" loading="lazy" />');

    // Code blocks
    html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
    
    // Inline code
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

    // Horizontal rule
    html = html.replace(/^---$/gim, '<hr />');

    // Paragraphs (split by double newlines)
    html = html.split('\n\n').map(para => {
      para = para.trim();
      if (para && !para.match(/^<[h|u|o|p|d]/)) {
        return '<p>' + para + '</p>';
      }
      return para;
    }).join('\n');

    // Line breaks
    html = html.replace(/\n/g, '<br />');

    // Lists (basic support)
    html = html.replace(/^\* (.*$)/gim, '<li>$1</li>');
    html = html.replace(/^- (.*$)/gim, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>');

    return { html, metadata };
  }
};

/**
 * Get article filename from URL query parameter
 * @returns {string|null} - Article filename or null
 */
function getArticleFromURL() {
  const params = new URLSearchParams(window.location.search);
  return params.get('article');
}

/**
 * Load and display a single article
 */
async function loadArticle() {
  const articleName = getArticleFromURL();
  const articleContent = document.getElementById('article-content');
  
  if (!articleName || !articleContent) {
    if (articleContent) {
      articleContent.innerHTML = '<p class="error-message">Article not found. <a href="articles.html">Back to Articles</a></p>';
    }
    return;
  }

  try {
    const response = await fetch(`articles/${articleName}.md`);
    if (!response.ok) {
      throw new Error('Article not found');
    }
    
    const markdown = await response.text();
    const { html, metadata } = markdownParser.parse(markdown);
    
    // Update page title and meta tags
    if (metadata.title) {
      document.title = `${metadata.title} | Kijoe`;
      const ogTitle = document.querySelector('meta[property="og:title"]');
      if (ogTitle) {
        ogTitle.setAttribute('content', `${metadata.title} | Kijoe`);
      }
    }
    
    if (metadata.excerpt) {
      const metaDesc = document.querySelector('meta[name="description"]');
      if (metaDesc) {
        metaDesc.setAttribute('content', metadata.excerpt);
      }
    }

    // Display article
    articleContent.innerHTML = `
      <header class="article-header">
        ${metadata.title ? `<h1 class="article-title">${metadata.title}</h1>` : ''}
        <div class="article-meta">
          ${metadata.date ? `<span class="article-date"><i class="fas fa-calendar"></i> ${metadata.date}</span>` : ''}
          ${metadata.author ? `<span class="article-author"><i class="fas fa-user"></i> ${metadata.author}</span>` : ''}
        </div>
      </header>
      <div class="article-body">
        ${html}
      </div>
    `;
  } catch (error) {
    articleContent.innerHTML = `
      <p class="error-message">
        Error loading article: ${error.message}. 
        <a href="articles.html">Back to Articles</a>
      </p>
    `;
  }
}

/**
 * Load and display article list
 */
async function loadArticleList() {
  const articlesList = document.getElementById('articles-list');
  
  if (!articlesList) return;

  try {
    // Get list of articles from a manifest or fetch directory listing
    // For simplicity, we'll use a predefined list or fetch from a JSON file
    // Since GitHub Pages doesn't support directory listing, we'll create a simple manifest
    
    // Try to fetch articles.json first, if it doesn't exist, use fallback
    let articles = [];
    
    try {
      const response = await fetch('articles/articles.json');
      if (response.ok) {
        articles = await response.json();
      }
    } catch (e) {
      // If articles.json doesn't exist, we'll scan for .md files
      // For now, use a fallback list
      articles = [
        { filename: 'welcome', title: 'Welcome to My Website', date: '2025-01-15', excerpt: 'A warm welcome message to visitors' }
      ];
    }

    if (articles.length === 0) {
      articlesList.innerHTML = '<p class="no-articles">No articles yet. Check back soon!</p>';
      return;
    }

    // Sort articles by date (newest first)
    articles.sort((a, b) => {
      if (!a.date || !b.date) return 0;
      return new Date(b.date) - new Date(a.date);
    });

    // Display articles
    articlesList.innerHTML = articles.map(article => {
      const articleDate = article.date ? new Date(article.date).toLocaleDateString('en-US', { 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric' 
      }) : '';
      
      return `
        <article class="article-card">
          <div class="article-card-content">
            <h3 class="article-card-title">
              <a href="article.html?article=${article.filename}">${article.title || 'Untitled'}</a>
            </h3>
            <div class="article-card-meta">
              ${articleDate ? `<span class="article-card-date"><i class="fas fa-calendar"></i> ${articleDate}</span>` : ''}
            </div>
            ${article.excerpt ? `<p class="article-card-excerpt">${article.excerpt}</p>` : ''}
            <a href="article.html?article=${article.filename}" class="article-card-link">
              Read more <i class="fas fa-arrow-right"></i>
            </a>
          </div>
        </article>
      `;
    }).join('');
  } catch (error) {
    articlesList.innerHTML = `
      <p class="error-message">
        Error loading articles: ${error.message}
      </p>
    `;
  }
}

/**
 * Initialize article system based on current page
 */
document.addEventListener('DOMContentLoaded', function() {
  // Check if we're on the article page or articles listing page
  if (window.location.pathname.includes('article.html')) {
    loadArticle();
  } else if (window.location.pathname.includes('articles.html')) {
    loadArticleList();
  }
});

