## Web scraping 

### 1. Introduction 

Web scraping means programmatically fetching web pages and pulling structured data out of them.

Web scraping has two parts:

    * Crawling: finding URLs and fetching the pages

    * Extraction: turning HTMSL (or JSON) into clean, structured records.

What role does it play?
    
    For the Knowledge discovery platform, a scraper is just another source connector. It sits next to Confluence, Sharepoint and 
    Git, and feeds the same chunk -> embed -> index pipeline. 

### 2. Techniques (cheapest first)


| Technique | When to use | Tools |
| --- | --- | --- |
| Official API, RSS or sitemap.xml | Always check for these first | requests/httpx |
| Hidden JSON APIs | Many single-page apps load their data from XHR calls. Find them in DevTools → Network and call them directly | httpx |
| Static HTML parsing | The content is already in the server's HTML | BeautifulSoup, lxml, selectolax, Scrapy |
| Headless browser | The content is drawn by JavaScript, or you need to scroll or click | Playwright, Selenium |
| Main-content extraction| You want article text without the menus, headers and footers | trafilatura, readability |
| LLM or vision extraction | Layouts are messy or change often (expensive, so use as a fallback) | An LLM with a schema |
	
### 3. Scalability

- Split the system into stages: 
    frontier (the URL queue) 
        → fetchers 
            → parsers 
                → storage. 

- Connect them with queues (SQS, Kafka or Redis) so each stage scales on its own.

- Frontier: normalize URLs, then dedup them with a seen-set (Redis, or a Bloom filter at very large scale). Give URLs priorities, 
and recrawl pages based on how often they change.

- Rate-limit per host, not globally. Total throughput comes from crawling many domains in parallel, not from hitting one site 
harder.

- Fetching: use async I/O (one process can handle hundreds of connections), keep connections open and reuse them, and retry with 
exponential backoff plus jitter. Honor the Retry-After header on 429 responses.

- Keep headless browsers in a separate, small pool. They cost roughly 10–50× more than plain HTTP, so send only JavaScript-heavy 
pages there.

- Crawl incrementally. Use 304 Not Modified responses plus content hashes, and only re-embed what actually changed. This saves 
more cost than anything else.

- Infrastructure: Scrapy with scrapy-redis, or workers on ECS/Lambda run by Step Functions or Airflow, which matches your stack. 
Add metrics per domain: success rate, latency, and the share of 429 responses.

### 4. Storage options

Use the same bronze/silver/gold layers as in your playbook:

    - Raw (bronze): gzipped HTML in S3, versioned and keyed by a stable doc_id. Re-parsing from here is cheap, and re-crawling isn't.
    
    - Clean records (silver): JSONL or Parquet in S3, queryable with Athena. Use Postgres or DynamoDB if you need lookups by key.
    
    - Crawl state (manifest): URL, ETag, Last-Modified, content hash, version and last fetch time, kept in SQLite (for the POC), DynamoDB or Postgres.
    
    - Frontier: Redis or SQS.
    
    - Serving: chunks and embeddings in OpenSearch or pgvector. Elasticsearch works if you need full-text search.

One design rule: make doc_id = sha256(canonical_url). This is the same lesson as finding C1 in your code review. Random UUIDs 
would break incremental indexing and any labels tied to chunk IDs.

### 5. POC

I built scraper_poc.py. It's an async crawler of about 250 lines that does the following:

respects robots.txt and rate-limits each host
retries with backoff and honors Retry-After
normalizes and dedups URLs and uses canonical links
sends conditional GETs and compares content hashes
writes raw HTML to bronze/, clean records to silver/pages.jsonl, and crawl state to manifest.db

I tested it against a local site:

First run: saved 3 new pages and skipped the /private/ page that robots.txt blocks.
Later run: the two pages that hadn't changed came back as 304, and it caught the one page I had edited.

Testing also turned up a subtle bug, which I fixed. When the home page came back 304 Not Modified, the crawler stopped following 
its links, so it missed changes on pages below it. It now follows links from the stored copy instead.

python scraper_poc.py --seed https://docs.example.com/ --max-pages 100 --delay 1.0

A good next step would be to plug the silver/pages.jsonl output into your existing ingestion script as a web source type. After 
that, you could swap in trafilatura for better main-text extraction.


Questions: 
First assumption is that the data extracted is stored as-is in a structured format. As-such there will be no change in any 
content of the data.

On Techniques
1. Explain different techniques in detail. 
    Small or basic examples demonstrating each of the techniques. 
    What is input and what is output?
2. What is Official API, RSS and stepmap.xml ?
    - what is it ?
    - what does it do ? 
    - what informtion does it contain?
3. When I am extracting page content from within an organization, say for example a confluence page, how does it work?
4. What metadata needs to be stored? Where / How to store the metadata?
    - For traceability 
    - Obesrvability and monitoring
5. How to check for updates on the pages?
On Storage Options (both structured data and metadata): 
- Is raw data stored as-is from various sources (permanently or per org data retention policy)
- Does the extraction of data from various sources also involve Parsing & Extraction (Extract text, 
headings, tables, lists, layout) or this is best implemented as a separate step in the process?
Since, data from various sources also needs to be processed (parsing and extraction), is it better done separately?
- If so, what are the trade-offs?
- Data storage format (bronze/silver/gold layers) - which data goes where ?


