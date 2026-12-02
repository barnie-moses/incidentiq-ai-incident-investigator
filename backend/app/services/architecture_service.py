"""Render the same reviewed graph returned in the JSON contract as an SVG."""
from html import escape

from backend.app.schemas.architecture import ArchitectureWorkflow


def render_workflow_svg(workflow: ArchitectureWorkflow) -> str:
    width, height = 260, 64
    nodes = {node.id: node for node in workflow.nodes}
    canvas_width = max(n.x for n in nodes.values()) + width + 40
    canvas_height = max(n.y for n in nodes.values()) + height + 40
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-20 0 {canvas_width} {canvas_height}" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(workflow.title)}</title>',
        f'<desc id="description">{escape(workflow.alt_text)}</desc>',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b"/></marker></defs>',
        '<rect x="-20" width="100%" height="100%" fill="#0f172a"/>',
        '<g font-family="Arial, sans-serif">',
    ]
    for edge in workflow.edges:
        a, b = nodes[edge.source], nodes[edge.target]
        if a.y == b.y:
            # Two opposite arrows use separate lanes for the revision loop.
            right = b.x > a.x
            x1 = a.x + (width if right else 0)
            x2 = b.x + (0 if right else width)
            y1 = y2 = a.y + (20 if right else 48)
            path = f'M {x1} {y1} L {x2} {y2}'
        elif edge.source == 'insufficient':
            x1, y1 = a.x + width / 2, a.y + height
            x2, y2 = b.x, b.y + height / 2
            path = f'M {x1} {y1} L {x1} {y2} L {x2} {y2}'
        else:
            x1, y1 = a.x + width / 2, a.y + height
            x2, y2 = b.x + width / 2, b.y
            path = f'M {x1} {y1} L {x2} {y2}'
        parts.append(f'<path d="{path}" fill="none" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>')
        if edge.label:
            x, y = (x1 + x2) / 2, (y1 + y2) / 2 - 6
            parts.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="12" fill="#cbd5e1" stroke="#0f172a" stroke-width="4" paint-order="stroke">{escape(edge.label)}</text>')
    for node in workflow.nodes:
        parts.extend([
            f'<rect x="{node.x}" y="{node.y}" width="{width}" height="{height}" rx="12" fill="#1e293b" stroke="#38bdf8"/>',
            f'<text x="{node.x + width / 2}" y="{node.y + 38}" text-anchor="middle" font-size="17" fill="#f8fafc">{escape(node.label)}</text>',
        ])
    parts.append('</g></svg>')
    return ''.join(parts)
