# Data Model: AI/Spec-Driven Book (Docusaurus)

## Book Structure Entities

### Book
- **name**: String - The title of the book
- **description**: String - Brief overview of the book's content
- **version**: String - Current version of the book
- **authors**: Array<String> - List of book authors
- **chapters**: Array<Chapter> - Collection of chapters in the book

### Chapter
- **id**: String - Unique identifier for the chapter
- **title**: String - Chapter title
- **description**: String - Brief summary of chapter content
- **sections**: Array<Section> - Collection of sections in the chapter
- **order**: Integer - Position in the book sequence
- **phase**: Enum("Research", "Foundation", "Analysis", "Synthesis") - The phase this chapter belongs to

### Section
- **id**: String - Unique identifier for the section
- **title**: String - Section title
- **content**: String - The main content of the section in Markdown format
- **subsections**: Array<Subsection> - Collection of subsections
- **order**: Integer - Position in the chapter sequence
- **navigationPath**: String - The navigation path for this section

### Subsection
- **id**: String - Unique identifier for the subsection
- **title**: String - Subsection title
- **content**: String - The main content of the subsection in Markdown format
- **order**: Integer - Position in the section sequence
- **relatedSections**: Array<String> - IDs of related sections for cross-referencing

### ContentElement
- **type**: Enum("text", "code", "diagram", "example", "exercise", "citation") - Type of content element
- **content**: String - The actual content
- **metadata**: Object - Additional information based on type
- **validationStatus**: Enum("pending", "verified", "needs_review") - Quality assurance status

## Navigation Entities

### NavigationTree
- **root**: NavigationNode - The root node of the navigation tree
- **searchIndex**: Object - Search index for the entire book
- **breadcrumbPath**: Array<String> - Path for breadcrumbs

### NavigationNode
- **id**: String - Unique identifier for the node
- **title**: String - Display title
- **path**: String - URL path for the node
- **children**: Array<NavigationNode> - Child nodes
- **parent**: String - ID of parent node (null for root)
- **order**: Integer - Display order in navigation

## Citation Entities

### Citation
- **id**: String - Unique identifier for the citation
- **type**: Enum("book", "journal", "web", "thesis", "conference", "report") - Type of source
- **authors**: Array<String> - List of authors
- **title**: String - Title of the work
- **journal**: String - Journal name (for journal articles)
- **publisher**: String - Publisher information
- **year**: Integer - Publication year
- **pages**: String - Page range (for journal articles)
- **doi**: String - Digital Object Identifier
- **url**: String - URL to the source
- **apaFormatted**: String - APA-style formatted citation
- **accessDate**: Date - Date the source was accessed

## Quality Assurance Entities

### QualityCheck
- **id**: String - Unique identifier for the quality check
- **type**: Enum("clarity", "accuracy", "reproducibility", "citation_validity", "link_validity") - Type of check
- **target**: String - ID of the target content element
- **status**: Enum("pending", "passed", "failed", "needs_revision") - Current status
- **comments**: String - Additional comments or notes
- **timestamp**: Date - When the check was performed
- **reviewer**: String - ID of the reviewer

### ValidationRule
- **id**: String - Unique identifier for the rule
- **description**: String - Description of the validation rule
- **scope**: Enum("book", "chapter", "section", "subsection", "element") - Scope of application
- **severity**: Enum("error", "warning", "info") - Severity level
- **validationFunction**: String - Name of the validation function to apply

## Relationships

1. **Book** 1 → * **Chapter**: A book contains multiple chapters
2. **Chapter** 1 → * **Section**: A chapter contains multiple sections
3. **Section** 1 → * **Subsection**: A section contains multiple subsections
4. **Chapter** 1 → * **ContentElement**: A chapter contains multiple content elements
5. **Chapter** 1 → 1 **NavigationNode**: Each chapter maps to a navigation node
6. **ContentElement** * → * **Citation**: Content elements can reference multiple citations
7. **ContentElement** 1 → * **QualityCheck**: Each content element can have multiple quality checks
8. **ValidationRule** * → * **ContentElement**: Validation rules apply to content elements

## State Transitions

### ContentElement States
- **Draft** → **Under Review** → **Needs Revision** → **Verified** → **Published**
- **Draft** → **Under Review** → **Verified** → **Published**

### QualityCheck States
- **Pending** → **In Progress** → **Passed** | **Failed** | **Needs Revision**

## Validation Rules

### Content Validation
- All content must be in valid Markdown format
- Code examples must follow syntax rules for the specified language
- All citations must be properly formatted in APA style
- All internal links must point to existing content
- All external links should be validated periodically

### Structure Validation
- Chapters must be ordered sequentially (0, 1, 2, ...)
- Sections within chapters must be ordered sequentially
- Navigation paths must correspond to actual content locations
- Cross-references must point to existing content elements

### Quality Validation
- All content elements must pass clarity checks
- All technical content must pass accuracy checks
- All code examples must pass reproducibility checks
- All citations must be verified for accuracy