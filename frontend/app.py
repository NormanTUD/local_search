import os
import re as python_re
import json
import io
import base64
import urllib.parse
import requests
import glob
from flask import Flask, request, jsonify, render_template, redirect, send_file

# IMPORTANT: import sympy AFTER saving reference to python's re module
import sympy
from sympy import symbols, sympify, simplify, expand, factor, solve, diff, integrate, limit, oo
from sympy.parsing.latex import parse_latex
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

app = Flask(__name__)

SEARXNG_URL = os.environ.get('SEARXNG_URL', 'http://searxng:8080')

# ============================================================
# Scientist Workstation Configuration
# ============================================================
# Set this to the directory you want to search locally (e.g., your papers/projects folder)
LOCAL_SEARCH_PATH = os.path.expanduser("~/Documents")

# ============================================================
# Bang Shortcuts Configuration
# ============================================================
BANGS = {
    '!paper': {
        'name': 'ArXiv Physics', 
        'url': 'https://arxiv.org/search/?query={query}&searchtype=all'
    },
    '!scholar': {
        'name': 'Google Scholar', 
        'url': 'https://scholar.google.com/scholar?q={query}'
    },
    '!ekz': {
        'name': 'eBay Kleinanzeigen',
        'url': 'https://www.kleinanzeigen.de/s-{query}/k0'
    },
    '!redbubble': {
        'name': 'Redbubble',
        'url': 'https://www.redbubble.com/shop/?query={query}&ref=search_box'
    },
    '!dwiki': {
        'name': 'Wikipedia (DE)',
        'url': 'https://de.wikipedia.org/w/index.php?search={query}&title=Spezial%3ASuche&fulltext=Suchen&ns0=1'
    },
    '!ewiki': {
        'name': 'Wikipedia (EN)',
        'url': 'https://en.wikipedia.org/w/index.php?search={query}&title=Special%3ASearch&go=Go&ns0=1'
    },
    '!github': {
        'name': 'GitHub',
        'url': 'https://github.com/search?q={query}&type=repositories'
    },
    '!pypi': {
        'name': 'PyPI',
        'url': 'https://pypi.org/search/?q={query}'
    },
    '!npm': {
        'name': 'NPM',
        'url': 'https://www.npmjs.com/search?q={query}'
    },
    '!yt': {
        'name': 'YouTube',
        'url': 'https://www.youtube.com/results?search_query={query}'
    },
    '!reddit': {
        'name': 'Reddit',
        'url': 'https://www.reddit.com/search/?q={query}'
    },
    '!gr': {
        'name': 'Google Reddit',
        'url': 'https://www.google.com/search?q=site:reddit.com+{query}'
    },
    '!so': {
        'name': 'StackOverflow',
        'url': 'https://stackoverflow.com/search?q={query}'
    },
    '!amazon': {
        'name': 'Amazon',
        'url': 'https://www.amazon.de/s?k={query}'
    },
    '!maps': {
        'name': 'Google Maps',
        'url': 'https://www.google.com/maps/search/{query}'
    },
    '!arch': {
        'name': 'Arch Wiki',
        'url': 'https://wiki.archlinux.org/index.php?search={query}'
    },
    '!mdn': {
        'name': 'MDN Web Docs',
        'url': 'https://developer.mozilla.org/en-US/search?q={query}'
    },
    '!crates': {
        'name': 'Crates.io',
        'url': 'https://crates.io/search?q={query}'
    },
    '!docker': {
        'name': 'Docker Hub',
        'url': 'https://hub.docker.com/search?q={query}'
    },
    '!genius': {
        'name': 'Genius Lyrics',
        'url': 'https://genius.com/search?q={query}'
    },
    '!cpan': {
        'name': 'CPAN',
        'url': 'https://metacpan.org/search?q={query}'
    },
    '!ddg': {
        'name': 'DuckDuckGo',
        'url': 'https://duckduckgo.com/?q={query}'
    },
    '!g': {
        'name': 'Google',
        'url': 'https://www.google.com/search?q={query}'
    },
    '!b': {
        'name': 'Bing',
        'url': 'https://www.bing.com/search?q={query}'
    },
    '!wa': {
        'name': 'Wolfram Alpha',
        'url': 'https://www.wolframalpha.com/input?i={query}'
    },
    '!translate': {
        'name': 'DeepL',
        'url': 'https://www.deepl.com/translator#auto/de/{query}'
    },
    '!imdb': {
        'name': 'IMDb',
        'url': 'https://www.imdb.com/find/?q={query}'
    },
    '!gutefrage': {
        'name': 'Gutefrage',
        'url': 'https://www.google.com/search?q=site:gutefrage.net+{query}'
    },
    '!quora': {
        'name': 'Quora',
        'url': 'https://www.google.com/search?q=site:quora.com+{query}'
    }
}

# ============================================================
# Filter Presets
# ============================================================
FILTER_PRESETS = {
    'last_hour': '&time_range=hour',
    'last_day': '&time_range=day',
    'last_week': '&time_range=week',
    'last_month': '&time_range=month',
    'last_year': '&time_range=year',
    'images': '&categories=images',
    'videos': '&categories=videos',
    'news': '&categories=news',
    'files': '&categories=files',
    'science': '&categories=science',
    'it': '&categories=it',
    'music': '&categories=music',
}


def search_local_files(query):
    """Search for files in the LOCAL_SEARCH_PATH matching the query."""
    results = []
    try:
        # Simple case-insensitive glob-based search
        search_pattern = f"**/*{query}*"
        files = glob.glob(os.path.join(LOCAL_SEARCH_PATH, search_pattern), recursive=True)
        
        for f in files[:20]: # Limit to 20 local hits for speed
            name = os.path.basename(f)
            is_img = any(f.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg'])
            results.append({
                'title': name,
                'url': f"/local-file/{urllib.parse.quote(f)}",
                'content': f"Local path: {f}",
                'engine': 'Local Indexer',
                'is_image': is_img,
                'is_local': True
            })
    except Exception as e:
        print(f"Local search error: {e}")
    return results


def detect_math_expression(query):
    """Detect if query is a math expression that should be evaluated."""
    if query in ('%s', '%S') or query.startswith('%'):
        return False
    if len(query) < 2:
        return False
    math_patterns = [
        r'^\s*[\d\.\+\-\*\/\^\(\)\s]+\s*$',
        r'(solve|integrate|diff|limit|sum|product|simplify|expand|factor)\s*\(',
        r'(sin|cos|tan|log|ln|exp|sqrt|abs)\s*\(',
        r'(plot|graph)\s+',
        r'\\(frac|sqrt|int|sum|prod|lim|sin|cos|tan)',
        r'(derivative|integral)\s+of',
        r'=\s*0',
        r'\d+\s*[\+\-\*\/\^]\s*\d+',
    ]
    for pattern in math_patterns:
        if python_re.search(pattern, query, python_re.IGNORECASE):
            return True
    return False


def detect_latex(query):
    """Detect if query contains LaTeX."""
    latex_indicators = ['\\frac', '\\sqrt', '\\int', '\\sum', '\\prod',
                        '\\lim', '\\alpha', '\\beta', '\\gamma', '\\delta',
                        '\\infty', '\\partial', '\\nabla', '\\vec',
                        '\\matrix', '\\begin{', '\\end{', '\\left', '\\right',
                        '^{', '_{', '\\cdot', '\\times', '\\div']
    return any(ind in query for ind in latex_indicators)


def evaluate_math(expression):
    """Evaluate a mathematical expression using sympy."""
    try:
        x, y, z, t, n, k = symbols('x y z t n k')
        result = {}

        expr_clean = expression.strip()

        if not expr_clean or expr_clean in ('%s', '%S'):
            return {'error': 'Empty or invalid expression'}

        if detect_latex(expr_clean):
            try:
                parsed = parse_latex(expr_clean)
                result['parsed_latex'] = str(parsed)
                result['simplified'] = str(simplify(parsed))
                result['latex_rendered'] = sympy.latex(parsed)
                return result
            except Exception as e:
                result['latex_error'] = str(e)

        if python_re.match(r'^(plot|graph)\s+', expr_clean, python_re.IGNORECASE):
            func_str = python_re.sub(r'^(plot|graph)\s+', '', expr_clean, flags=python_re.IGNORECASE)
            try:
                expr = sympify(func_str)
                result['expression'] = str(expr)
                result['latex'] = sympy.latex(expr)
                result['plot'] = generate_plot(expr)
                return result
            except Exception as e:
                result['plot_error'] = str(e)

        if 'solve' in expr_clean.lower():
            match = python_re.match(r'solve\s*\((.+)\)', expr_clean, python_re.IGNORECASE)
            if match:
                try:
                    inner = match.group(1)
                    expr = sympify(inner)
                    solutions = solve(expr, x)
                    result['solutions'] = [str(s) for s in solutions]
                    result['latex'] = sympy.latex(solutions)
                    return result
                except Exception as e:
                    result['solve_error'] = str(e)

        if 'integrate' in expr_clean.lower() or 'integral' in expr_clean.lower():
            match = python_re.match(r'(?:integrate|integral)\s*\((.+)\)', expr_clean, python_re.IGNORECASE)
            if match:
                try:
                    inner = match.group(1)
                    expr = sympify(inner)
                    integral_result = integrate(expr, x)
                    result['integral'] = str(integral_result)
                    result['latex'] = sympy.latex(integral_result)
                    return result
                except Exception as e:
                    result['integral_error'] = str(e)

        if 'diff' in expr_clean.lower() or 'derivative' in expr_clean.lower():
            match = python_re.match(r'(?:diff|derivative)\s*\((.+)\)', expr_clean, python_re.IGNORECASE)
            if match:
                try:
                    inner = match.group(1)
                    expr = sympify(inner)
                    deriv = diff(expr, x)
                    result['derivative'] = str(deriv)
                    result['latex'] = sympy.latex(deriv)
                    return result
                except Exception as e:
                    result['diff_error'] = str(e)

        if 'limit' in expr_clean.lower():
            match = python_re.match(r'limit\s*\((.+),\s*(.+),\s*(.+)\)', expr_clean, python_re.IGNORECASE)
            if match:
                try:
                    expr = sympify(match.group(1))
                    var = symbols(match.group(2).strip())
                    point = sympify(match.group(3))
                    lim = limit(expr, var, point)
                    result['limit'] = str(lim)
                    result['latex'] = sympy.latex(lim)
                    return result
                except Exception as e:
                    result['limit_error'] = str(e)

        try:
            expr = sympify(expr_clean)
            result['expression'] = str(expr)
            result['simplified'] = str(simplify(expr))
            result['expanded'] = str(expand(expr))
            result['factored'] = str(factor(expr))
            result['latex'] = sympy.latex(expr)

            try:
                numerical = float(expr.evalf())
                result['numerical'] = numerical
            except:
                pass

            if expr.free_symbols:
                first_sym = list(expr.free_symbols)[0]
                result['derivative'] = str(diff(expr, first_sym))
                result['integral'] = str(integrate(expr, first_sym))

            return result
        except Exception as e:
            result['error'] = str(e)

        return result
    except Exception as e:
        return {'error': str(e)}


def generate_plot(expr, x_range=(-10, 10), num_points=500):
    """Generate a plot of a mathematical expression and return as base64."""
    try:
        x = symbols('x')
        f = sympy.lambdify(x, expr, modules=['numpy'])

        x_vals = np.linspace(x_range[0], x_range[1], num_points)

        try:
            y_vals = f(x_vals)
            if np.isscalar(y_vals):
                y_vals = np.full_like(x_vals, y_vals)
        except:
            y_vals = np.array([float(expr.subs('x', xi).evalf()) for xi in x_vals])

        y_vals = np.where(np.abs(y_vals) > 1000, np.nan, y_vals)

        # Matplotlib theming to match Glassmorphism Midnight Cyber
        fig, ax = plt.subplots(1, 1, figsize=(10, 6))
        ax.plot(x_vals, y_vals, color='#00d4ff', linewidth=2.5) # Cyan accent
        ax.axhline(y=0, color='#888888', linewidth=1)
        ax.axvline(x=0, color='#888888', linewidth=1)
        ax.grid(True, color='#ffffff', alpha=0.1)
        ax.set_xlabel('x', color='#e0e0e0')
        ax.set_ylabel('f(x)', color='#e0e0e0')
        ax.set_title(f'f(x) = {sympy.latex(expr)}', color='#00d4ff')
        
        ax.tick_params(colors='#e0e0e0')
        for spine in ax.spines.values():
            spine.set_color('#333333')

        buf = io.BytesIO()
        # Transparent background for the plot
        fig.savefig(buf, format='png', dpi=120, bbox_inches='tight',
                    facecolor='none', edgecolor='none', transparent=True)
        plt.close(fig)
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        return img_base64
    except Exception as e:
        return None


def search_searxng(query, categories=None, time_range=None, language=None, page=1):
    """Query the SearXNG backend."""
    params = {
        'q': query,
        'format': 'json',
        'pageno': page,
    }
    if categories:
        params['categories'] = categories
    if time_range:
        params['time_range'] = time_range
    if language:
        params['language'] = language

    try:
        resp = requests.get(f'{SEARXNG_URL}/search', params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        else:
            return {'error': f'SearXNG returned status {resp.status_code}', 'results': []}
    except requests.exceptions.RequestException as e:
        return {'error': str(e), 'results': []}


@app.route('/local-file/<path:filepath>')
def serve_local_file(filepath):
    """Serve a local file or image for preview in the UI."""
    decoded_path = urllib.parse.unquote(filepath)
    if os.path.exists(decoded_path):
        return send_file(decoded_path)
    return "File not found", 404


@app.route('/')
def index():
    """Main search page."""
    param = request.args.get('param', '').strip()

    if not param:
        return render_template('index.html', bangs=BANGS, filters=FILTER_PRESETS)

    # Check for bang shortcuts
    for bang, config in sorted(BANGS.items(), key=lambda x: -len(x[0])):
        if bang in param:
            query = param.replace(bang, '').strip()
            url = config['url'].replace('{query}', urllib.parse.quote_plus(query))
            return redirect(url)

    # Check for subreddit pattern
    if python_re.match(r'^r\/[a-zA-Z0-9_]+\/?$', param):
        return redirect(f'https://reddit.com/{param}')

    # Check for math/latex
    is_math = detect_math_expression(param)
    is_latex = detect_latex(param)

    math_result = None
    if is_math or is_latex:
        try:
            math_result = evaluate_math(param)
        except Exception:
            math_result = None

    # Get search filters from query params
    categories = request.args.get('categories', None)
    time_range = request.args.get('time_range', None)
    language = request.args.get('language', None)
    page = request.args.get('page', 1, type=int)

    # 1. Search Local System
    local_results = []
    if page == 1 and not categories: # Only show local files on page 1 of general searches
        local_results = search_local_files(param)

    # 2. Search via SearXNG
    search_results = search_searxng(param, categories=categories,
                                     time_range=time_range, language=language, page=page)
    
    # 3. Merge results
    if 'results' in search_results:
        search_results['results'] = local_results + search_results['results']
    else:
        search_results['results'] = local_results

    return render_template('results.html',
                           query=param,
                           results=search_results,
                           math_result=math_result,
                           is_math=is_math,
                           is_latex=is_latex,
                           bangs=BANGS,
                           filters=FILTER_PRESETS,
                           current_categories=categories,
                           current_time_range=time_range,
                           current_language=language,
                           current_page=page)


@app.route('/api/search')
def api_search():
    """JSON API endpoint for search."""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'error': 'No query provided'}), 400

    categories = request.args.get('categories', None)
    time_range = request.args.get('time_range', None)
    language = request.args.get('language', None)
    page = request.args.get('page', 1, type=int)

    results = search_searxng(query, categories=categories,
                              time_range=time_range, language=language, page=page)
    return jsonify(results)


@app.route('/api/math', methods=['POST'])
def api_math():
    """API endpoint for math evaluation."""
    data = request.get_json()
    if not data or 'expression' not in data:
        return jsonify({'error': 'No expression provided'}), 400

    result = evaluate_math(data['expression'])
    return jsonify(result)


@app.route('/api/plot', methods=['POST'])
def api_plot():
    """API endpoint for generating plots."""
    data = request.get_json()
    if not data or 'expression' not in data:
        return jsonify({'error': 'No expression provided'}), 400

    try:
        x = symbols('x')
        expr = sympify(data['expression'])
        x_min = data.get('x_min', -10)
        x_max = data.get('x_max', 10)
        img = generate_plot(expr, x_range=(x_min, x_max))
        if img:
            return jsonify({'plot': img, 'latex': sympy.latex(expr)})
        else:
            return jsonify({'error': 'Could not generate plot'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/latex', methods=['POST'])
def api_latex():
    """API endpoint for LaTeX rendering/parsing."""
    data = request.get_json()
    if not data or 'latex' not in data:
        return jsonify({'error': 'No LaTeX provided'}), 400

    try:
        parsed = parse_latex(data['latex'])
        result = {
            'parsed': str(parsed),
            'simplified': str(simplify(parsed)),
            'latex_output': sympy.latex(simplify(parsed)),
        }

        try:
            result['numerical'] = float(parsed.evalf())
        except:
            pass

        if parsed.free_symbols:
            var = list(parsed.free_symbols)[0]
            result['derivative'] = sympy.latex(diff(parsed, var))
            result['integral'] = sympy.latex(integrate(parsed, var))

        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/latex')
def latex_editor():
    """LaTeX editor/tester page."""
    return render_template('latex.html')


@app.route('/plot')
def plot_page():
    """Interactive plot page."""
    return render_template('plot.html')


@app.route('/filters')
def filter_builder():
    """Advanced filter builder page."""
    return render_template('filters.html', bangs=BANGS, filters=FILTER_PRESETS)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
