# Quickstart Guide: AI/Spec-Driven Book (Docusaurus)

## Prerequisites

- Node.js (version 18 or higher)
- npm or yarn package manager
- Git for version control
- Text editor or IDE

## Setup Instructions

### 1. Clone and Initialize the Repository

```bash
# Clone the repository
git clone <repository-url>
cd <repository-name>

# Navigate to the website directory
cd website

# Install dependencies
npm install
# OR if using yarn
yarn install
```

### 2. Start the Development Server

```bash
# Start the development server
npm start
# OR if using yarn
yarn start
```

This will start the Docusaurus development server at `http://localhost:3000`.

### 3. Project Structure Overview

```
website/
├── docusaurus.config.js      # Main configuration file
├── sidebars.js               # Navigation structure
├── static/                   # Static assets (images, documents)
├── src/
│   ├── components/           # Custom React components
│   ├── pages/                # Additional pages
│   └── css/                  # Custom styles
├── docs/                     # Book content
│   ├── intro/
│   ├── research/             # Phase 1 content
│   ├── foundation/           # Phase 2 content
│   ├── analysis/             # Phase 3 content
│   └── synthesis/            # Phase 4 content
└── blog/                     # Optional blog content
```

## Adding New Content

### 1. Create a New Chapter

Create a new markdown file in the appropriate phase directory:

```bash
# Create a new chapter in the research phase
touch docs/research/new-chapter.md
```

### 2. Format Your Content

```markdown
---
title: Chapter Title
sidebar_label: Chapter Title
description: Brief description of the chapter
keywords: [keyword1, keyword2, keyword3]
---

# Chapter Title

## Section 1

Your content here...

## Section 2

More content here...

### Subsection

Detailed information here...
```

### 3. Update Navigation

Add your new chapter to `sidebars.js`:

```javascript
module.exports = {
  docs: [
    {
      type: 'category',
      label: 'Research Phase',
      items: [
        'research/existing-chapter',
        'research/new-chapter',  // Add this line
      ],
    },
    // ... other categories
  ],
};
```

## Adding Citations

Use the following format for APA-style citations:

```markdown
According to recent research [Smith et al., 2023], the approach shows significant benefits.

### References

[Smith, J., & Doe, A. (2023). Title of the paper. *Journal Name*, Volume(Issue), pages. https://doi.org/xx.xxxx/xxxxx]
```

## Code Examples

For code examples that need to be reproducible:

```markdown
### Example: Basic Setup

```javascript
// Example code that readers can reproduce
const example = () => {
  console.log("Hello, Docusaurus!");
};
example();
```

This code demonstrates how to...
```

## Quality Assurance Checks

Before publishing content, ensure:

1. **Clarity**: Content is understandable for AI/CS students
2. **Accuracy**: Technical information is correct
3. **Reproducibility**: All examples can be reproduced
4. **Citation Validity**: All references follow APA style
5. **Link Validity**: All internal and external links work

Run the following command to check for broken links:

```bash
npm run build
# Check the build output for any warnings or errors
```

## Building for Production

```bash
# Build the static site
npm run build
# OR if using yarn
yarn build
```

The built site will be available in the `build/` directory and can be deployed to any static hosting service.

## Common Commands

```bash
# Start development server
npm start

# Build static site
npm run build

# Serve built site locally (for testing)
npm run serve

# Deploy to GitHub Pages (if configured)
npm run deploy
```