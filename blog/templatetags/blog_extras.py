from django import template
from bs4 import BeautifulSoup, NavigableString
import re

register = template.Library()

@register.filter
def truncatehtmlwords(html, num_words=8):
    soup = BeautifulSoup(html, "html.parser")
    word_count = 0
    done = False

    def truncate_node(node):
        nonlocal word_count, done
        if done:
            return None
        if isinstance(node, NavigableString):
            words = str(node).split()
            if word_count + len(words) <= num_words:
                word_count += len(words)
                return node
            else:
                remaining = num_words - word_count
                word_count = num_words
                done = True
                return NavigableString(' '.join(words[:remaining]) + '…')
        else:
            new_node = soup.new_tag(node.name)
            for attr, value in node.attrs.items():
                new_node[attr] = value
            for child in node.contents:
                if done:
                    break
                new_child = truncate_node(child)
                if new_child:
                    new_node.append(new_child)
            return new_node

    truncated_nodes = []
    for child in soup.contents:
        if done:
            break
        truncated_nodes.append(truncate_node(child))

    return ''.join(str(c) for c in truncated_nodes)

@register.filter
def first_image(html):
    match = re.search(r'<img\s[^>]*>', html, re.IGNORECASE)
    if match:
        return match.group(0)
    return None

@register.filter
def remove_first_image(html):
    return re.sub(r'<img[^>]*>', '', html, count=1, flags=re.IGNORECASE)