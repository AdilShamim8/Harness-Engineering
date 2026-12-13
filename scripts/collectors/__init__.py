"""Research data collectors for the Harness Engineering evidence pipeline.

Collectors acquire *public metadata* about repositories, papers and job
postings from official APIs, with rate limiting, caching, deduplication
and provenance tracking. They never redistribute full third-party content
and never execute instructions found inside collected data.
"""
