"""Link editorial selections to the dated source tables, without rewriting older editions."""
import json
import re
from urllib.parse import urlsplit


def _identity(link):
    url = urlsplit(link)
    if url.scheme != 'https' or not url.netloc or url.username or url.password:
        raise ValueError('Unsafe issue link')
    if url.netloc == 'arxiv.org':
        match = re.fullmatch(r'/(?:abs|pdf|html)/(\d{4}\.\d{4,5}v\d+)(?:\.pdf)?', url.path)
        if not match:
            raise ValueError('Use a versioned paper in the monthly issue')
        return match[1]
    return link.partition('#')[0]


def validate_issue(digest, tables):
    issue = digest['public_issue']
    articles = issue['articles']
    themes = {t['id']: t for t in digest['themes']}
    sources = {_identity(s['evidence_url']) for s in digest['citations']}
    sources.update(p['paper'] + p['version'] for p in digest.get('recheck', {}).get('focus', []))
    ids = {}
    for a in articles:
        if not re.fullmatch('[a-z0-9-]+', a['id']) or a['id'] in ids:
            raise ValueError('Repeated or invalid issue article')
        ids[a['id']] = a['topic']
        if a['theme'] not in themes or a['topic'] not in themes[a['theme']]['topic_ids']:
            raise ValueError('Issue feature disconnected from its theme: ' + a['id'])
        if not all(a.get(k) for k in ('name', 'section', 'title', 'intro', 'body', 'tip', 'src')):
            raise ValueError('Incomplete issue feature: ' + a['id'])
        # An engineering benchmark can live on a PR cited by the same project's release.
        links = [_identity(link) for _, link in a['src']]
        projects = {s.split('/releases/tag/')[0] for s in links if s in sources and '/releases/tag/' in s}
        for link in links:
            if link not in sources and not any(re.fullmatch(re.escape(prj) + r'/pull/\d+', link) for prj in projects):
                raise ValueError('Source outside monthly evidence: ' + link)
    if not issue.get('changes'):
        return None
    prior = next((r for r in tables['ic_monthly_scopes'] if r['scope_id'] == issue['previous_scope']), None)
    if not prior or prior['period_id'] >= digest['period_id'] or not prior.get('digest_json'):
        raise ValueError('Missing prior monthly edition')
    old = json.loads(prior['digest_json'])
    if old['scope_id'] != prior['scope_id'] or old['period_id'] != prior['period_id']:
        raise ValueError('Prior edition does not match canonical scope')
    previous = {t['id']: t for t in old['themes']}
    linked = {}
    for c in issue['changes']:
        if (c['article'] not in ids or c['article'] in linked or c['previous'] not in previous
                or not all(c.get(field) for field in ('question', 'delta', 'test'))):
            raise ValueError('Unresolved monthly comparison: ' + c['article'])
        theme = previous[c['previous']]
        if ids[c['article']] not in theme['topic_ids']:
            raise ValueError('Previous judgment does not cover this topic: ' + c['article'])
        linked[c['article']] = dict(id=theme['id'], title=theme['title_zh'], assessment=theme['judgment_zh'])
    return dict(scope=digest['scope_id'], prior=prior['scope_id'], month=old['period_id'], linked=linked)
