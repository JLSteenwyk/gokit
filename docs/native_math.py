"""Build native MathML so the HTML manual also works without a network."""

from docutils import nodes
from docutils.utils.math.latex2mathml import tex2mathml


def render_math(translator, node):
    block = isinstance(node, nodes.math_block)
    tag = "div" if block else "span"
    translator.body.append(translator.starttag(node, tag, "", CLASS="math notranslate"))
    translator.body.append(tex2mathml(node.astext(), as_block=block))
    translator.body.append(f"</{tag}>")
    raise nodes.SkipNode


def setup(app):
    app.add_html_math_renderer(
        "native",
        inline_renderers=(render_math, None),
        block_renderers=(render_math, None),
    )
    return {"parallel_read_safe": True, "parallel_write_safe": True}
