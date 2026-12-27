# Consulted provisions

`tools.law` stores each provision that was looked up as `law/<act>/<version>/<section>.json`: the German text with sentence numbers where the source marks them, the source link, version and digests. Files of a version are never changed. `law/<act>/status.json` names the version seen last, the date of the check and the source's own notices, such as amendments that its text does not yet include.

These are working copies for navigation, not an authentic or complete edition. The text layout is generated; the original XML stays in the local cache.

# Legal work index

Future curated metadata/aliases for individual legal works and scopes. Do not edit the stored German text by hand or scrape all statutes into Git.

Start with federal tax source priorities in the root README, each entry pointing to source ID, work ID/external identifiers, verified metadata, scope and known version gaps. Use exact source text on demand. A selected external reference does not mean a version has been downloaded or reviewed.

Before adding a new domain, add a source profile, test fixtures and actual retrieval verification. Do not infer a user's tax obligations from this index.
