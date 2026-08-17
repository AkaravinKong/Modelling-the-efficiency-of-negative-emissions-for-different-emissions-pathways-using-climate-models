"""
paf_common.py — shared definitions for the MAGICC 7.6 presentation notebooks.

ONE place for: cache paths, PAF, compensating-flux (CF), colours, figure saving.
Both Default_present.ipynb and monte_present.ipynb import from here so the two
analyses can never drift apart (same GTC_PER_PPM, same PAF denominator, same CF).

Usage
-----
    from paf_common import *
    D    = load_default()              # {'fossil'|'afolu'|'ocean': master}
    M    = load_monte('con', 1, 2030)  # {'baseline','fossil','afolu','ocean'}
    fig_section('03_ssp_headline')     # create + CLEAR that figure folder
    save(fig, 'paf_all_ssp')           # -> figures/<nb>/03_ssp_headline/paf_all_ssp.png
"""

import os
import glob
import pickle

import numpy as np

# ----------------------------------------------------------------------------
# paths (resolved relative to THIS file, so the notebooks work from anywhere)
# ----------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))          # .../7.6/Present
V76 = os.path.dirname(HERE)                                # .../7.6
CACHE = os.path.join(V76, 'RUN on colab', 'CACHE')
CACHE_DEFAULT = os.path.join(CACHE, 'Default')
CACHE_MONTE = os.path.join(CACHE, 'Monte 100')
FIGROOT = os.path.join(HERE, 'figures')
MC_PARAMS = os.path.join(V76, '..', 'Working File', 'marine_cdr', 'mc100_params.json')

# ----------------------------------------------------------------------------
# constants — the single source of truth
# ----------------------------------------------------------------------------
GTC_PER_PPM = 2.123
YEAR_START, YEAR_END = 2014, 2100

SSPS = ['SSP1-1.9', 'SSP1-2.6', 'SSP2-4.5', 'SSP5-3.4-OS', 'SSP3-7.0', 'SSP5-8.5']

# The two ends of the concentration range. A six-panel grid written into a 160 mm text block
# leaves each panel under 55 mm wide, so the body carries the two pathways that *bracket*
# the range rather than a selection from it, and the full six go to the appendix. Bracketing
# is defensible where the claim is a trend; an exception must still be shown where it occurs.
SSPS_BODY = [SSPS[0], SSPS[-1]]
TYPES = ['fossil', 'afolu', 'ocean']

# reference ("default") CDR set-up — every dimension figure varies ONE of these
REF = dict(mode='con', size=1, timing=2030, type='fossil')
REF_SSP = 'SSP5-8.5'          # SSP used for single-SSP supporting figures

# Default grid (v2 masters)
MODES = ['con', 'pulse']
SIZES = [1, 2, 3, 5]
TIMINGS = [2030, 2040, 2050, 2060, 2070, 2080]
# Monte-Carlo grid (subset)
MC_SIZES = [1, 5]
MC_TIMINGS = [2030, 2050]

SSP_COLORS = {
    'SSP1-1.9': '#1a9850', 'SSP1-2.6': '#66bd63', 'SSP2-4.5': '#f0a202',
    'SSP5-3.4-OS': '#6baed6', 'SSP3-7.0': '#f46d43', 'SSP5-8.5': '#d73027',
}
TYPE_COLORS = {'fossil': '#c8455b', 'afolu': '#2e7d46', 'ocean': '#0b6e99',
               'baseline': '#000000'}
TYPE_LABEL = {'fossil': 'Fossil', 'afolu': 'AFOLU', 'ocean': 'Ocean (DIC)'}
LAND_C, OCEAN_C = '#8c6d31', '#1c7293'

# variables MAGICC leaves empty in the final year (stored as NaN in the v2 cache)
NAN_AT_2100 = {'grossdefo', 'regrowth_total', 'regrowth_plant', 'regrowth_detritus',
               'regrowth_soil', 'beta_eff', 'f_npp', 'f_resp', 'f_detritus', 'f_soil',
               'tau_plant', 'tau_detritus', 'tau_soil'}

# ----------------------------------------------------------------------------
# loaders
# ----------------------------------------------------------------------------
_dcache = {}


def load_default(version='v2'):
    """{'fossil'|'afolu'|'ocean': master}; master['baseline'] or master[(mode,size,timing)]."""
    key = ('default', version)
    if key not in _dcache:
        suffix = '_v2' if version == 'v2' else ''
        out = {}
        for t in TYPES:
            p = os.path.join(CACHE_DEFAULT, f'{t}_cdr_default_master{suffix}.pkl')
            with open(p, 'rb') as f:
                out[t] = pickle.load(f)
        _dcache[key] = out
    return _dcache[key]


def dget(master, ssp, mode=None, size=None, timing=None):
    """One run out of a Default master. Omit mode/size/timing for the baseline."""
    if mode is None:
        return master['baseline'][ssp]['default']
    return master[(mode, size, timing)][ssp]['default']


def load_monte(mode=None, size=None, timing=None):
    """Baseline only (no args) or {'baseline','fossil','afolu','ocean'} for one config."""
    if mode is None:
        key = ('mc', 'baseline')
        if key not in _dcache:
            with open(os.path.join(CACHE_MONTE, 'baseline_76.pkl'), 'rb') as f:
                _dcache[key] = pickle.load(f)
        return _dcache[key]
    key = ('mc', mode, size, timing)
    if key not in _dcache:
        out = {'baseline': load_monte()}
        for t in TYPES:
            p = os.path.join(CACHE_MONTE, f'cdr_{t}_{mode}_{size}_{timing}.pkl')
            with open(p, 'rb') as f:
                out[t] = pickle.load(f)
        _dcache[key] = out
    return _dcache[key]


def mc_indices(mc=None):
    mc = mc or load_monte()
    return sorted(mc[SSPS[0]].keys())


def load_params():
    """The 163 AR6 parameters for each of the 100 sets -> {idx: {PARAM: value}}."""
    import json
    with open(os.path.normpath(MC_PARAMS)) as f:
        mc = json.load(f)
    return {int(k): v for k, v in mc['params'].items()}


# ----------------------------------------------------------------------------
# series helpers
# ----------------------------------------------------------------------------
def years(run):
    return np.array(sorted(run['co2'].keys()))


def ser(run, var, yrs=None):
    """Variable as a float array on `yrs` (default: all cached years)."""
    yrs = years(run) if yrs is None else yrs
    return np.array([run[var].get(int(y), np.nan) for y in yrs], dtype=float)


# ----------------------------------------------------------------------------
# CDR deployment  (control-total: pulse and continuous deploy the SAME amount)
# ----------------------------------------------------------------------------
def total_cdr(size, timing):
    """Total carbon deployed over the run [GtC] — identical for con and pulse."""
    return size * (2100 - timing + 1)


def deployed(yrs, mode, size, timing):
    """Cumulative CDR deployed by each year [GtC]; NaN before the start year."""
    yrs = np.asarray(yrs)
    if mode == 'pulse':                      # everything in the start year
        cum = np.where(yrs >= timing, total_cdr(size, timing), np.nan)
    else:                                    # continuous: grows linearly
        cum = np.where(yrs >= timing, size * (yrs - timing + 1), np.nan)
    return cum.astype(float)


def rate(yrs, mode, size, timing):
    """CDR applied in each single year [GtC/yr] (the injection, not the response)."""
    yrs = np.asarray(yrs)
    if mode == 'pulse':
        return np.where(yrs == timing, total_cdr(size, timing), 0.0).astype(float)
    return np.where(yrs >= timing, float(size), 0.0)


# ----------------------------------------------------------------------------
# PAF — perturbation airborne fraction (Jones et al. 2016)
# ----------------------------------------------------------------------------
def paf(co2_base, co2_cdr, yrs, mode, size, timing):
    """PAF(t) [%] = atmospheric drawdown / CDR deployed so far."""
    draw = (np.asarray(co2_base, float) - np.asarray(co2_cdr, float)) * GTC_PER_PPM
    return draw / deployed(yrs, mode, size, timing) * 100.0


def paf_default(D, ssp, mode=None, size=None, timing=None, cdr_type=None, at=None):
    """PAF from the Default cache. `at=2100` returns a scalar, otherwise (years, PAF)."""
    mode = mode or REF['mode']; size = size or REF['size']
    timing = timing or REF['timing']; cdr_type = cdr_type or REF['type']
    m = D[cdr_type]
    b = dget(m, ssp)
    c = dget(m, ssp, mode, size, timing)
    y = years(b)
    p = paf(ser(b, 'co2', y), ser(c, 'co2', y), y, mode, size, timing)
    if at is None:
        return y, p
    return float(p[y == at][0])


def paf_monte(M, ssp, cdr_type, mode, size, timing, at=2100):
    """PAF at `at` for every parameter set -> np.array (one value per set)."""
    ids = mc_indices(M['baseline'])
    out = []
    for i in ids:
        b = M['baseline'][ssp][i]['co2'][at]
        c = M[cdr_type][ssp][i]['co2'][at]
        out.append((b - c) * GTC_PER_PPM / total_cdr(size, timing) * 100.0)
    return np.array(out)


# ----------------------------------------------------------------------------
# Compensating flux (CF) — MUST use the NATURAL sink response
# ----------------------------------------------------------------------------
#   The reservoir the CDR is injected into reports a flux that already contains
#   the injection, so subtract it before comparing with the baseline:
#       natural_i = net_i - injected_i
#       CF_i      = flux_base_i - natural_i   (>= 0: the reservoir gives carbon back)
#   fossil  -> removal is in the atmosphere, neither flux is injected
#   afolu   -> injected into land   (via CO2B)
#   ocean   -> injected into ocean  (via DIC / rho)
INJECT = {'fossil': (0, 0), 'afolu': (1, 0), 'ocean': (0, 1)}


def cumtrapz(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    c = np.zeros(len(y))
    for i in range(1, len(y)):
        c[i] = c[i - 1] + 0.5 * (y[i] + y[i - 1]) * (x[i] - x[i - 1])
    return c


def smooth(y, w=5):
    """Centred rolling mean, for DISPLAY only (integrals always use the raw series).
    MAGICC's reported annual ocean flux carries ~0.05-0.09 GtC/yr numerical jitter,
    which dominates a CF signal of ~0.15 GtC/yr."""
    y = np.asarray(y, float)
    if w < 2:
        return y
    k = np.ones(w) / w
    pad = w // 2
    yp = np.pad(y, pad, mode='edge')
    return np.convolve(yp, k, mode='valid')[:len(y)]


def cf_natural(base, cdr, cdr_type, mode, size, timing, yrs=None, skip_first=True):
    """Cumulative CF from the start year. Returns dict with series + endpoint values.

    skip_first : MAGICC reports the ocean's response to a DIC removal one year late
        (the flux in the deployment year is unchanged), so subtracting the full
        injection in that year invents a CF of +1 x rate. Starting the window at
        timing+1 removes that artifact: it changes the ocean CF total by ~0.77 GtC
        and brings PAF-from-CF from 72.9 to 74.0 (direct PAF 75.3), while changing
        fossil/AFOLU by only 0.02 GtC. Set False to see the raw behaviour.

    NOT VALID FOR AN OCEAN PULSE. The decomposition assumes the removal shows up as a
    discrete flux term in the deployment year. For a pulse the air-sea exchange smears it
    over several years, so no injection-subtraction reproduces CF_total = (1 - PAF) * CDR:
    for ocean pulse 1 GtC/yr from 2030 on SSP5-8.5 it returns -40 GtC against a target of
    +27 (skip_first=False gives -5, shifting the injection by a year gives -5). Verified
    that no figure uses CF for a pulse -- Default 4a and the Monte-Carlo CF panel are both
    continuous. PAF itself is unaffected: it reads atmospheric CO2 only. To compare modes
    for ocean CDR use the extra air->sea uptake instead (Default_present 4c-b).
    """
    yrs = years(base) if yrs is None else yrs
    m = yrs >= (timing + 1 if skip_first else timing)
    yy = yrs[m]
    kL, kO = INJECT[cdr_type]
    inj = rate(yy, mode, size, timing)

    lb, ob = ser(base, 'land_flux', yy), ser(base, 'ocean_flux', yy)
    lc, oc = ser(cdr, 'land_flux', yy), ser(cdr, 'ocean_flux', yy)

    cf_l = lb - (lc - kL * inj)          # natural land give-back  [GtC/yr]
    cf_o = ob - (oc - kO * inj)          # natural ocean give-back [GtC/yr]

    int_l, int_o = cumtrapz(yy, cf_l), cumtrapz(yy, cf_o)
    tot = int_l[-1] + int_o[-1]
    return dict(years=yy, cf_land=cf_l, cf_ocean=cf_o,
                int_land=int_l, int_ocean=int_o,
                iL=float(int_l[-1]), iO=float(int_o[-1]), total=float(tot),
                f_land=float(int_l[-1] / tot) if abs(tot) > 1e-9 else np.nan,
                paf_from_cf=float(100.0 * (1 - tot / total_cdr(size, timing))))


# ----------------------------------------------------------------------------
# plotting helpers
# ----------------------------------------------------------------------------
SAVE = True          # set False to display only
SAVE_PDF = False     # also write a vector copy
DPI = 200
_notebook = 'default'
_section = None


def set_notebook(name):
    """'default' or 'monte' — selects figures/<name>/ as the output root."""
    global _notebook
    _notebook = name


def fig_section(name):
    """Create the section folder and CLEAR it, so re-runs never leave stale figures."""
    global _section
    _section = name
    d = os.path.join(FIGROOT, _notebook, name)
    os.makedirs(d, exist_ok=True)
    stale = glob.glob(os.path.join(d, '*.png')) + glob.glob(os.path.join(d, '*.pdf'))
    failed = 0
    for f in stale:
        try:
            os.remove(f)
        except OSError:
            failed += 1          # file locked/open elsewhere — it will be overwritten anyway
    if failed:
        print(f'  [fig_section] could not delete {failed} old file(s) in {name} '
              f'(close them if a stale figure lingers)')
    return d


def save(fig, name, keep_title=False, dest=None, fignum=None, relayout=True, letters=True):
    """Save with a fixed filename (overwrites); no-op when SAVE is False.

    Journal figures carry no title inside the plot: the description belongs in the caption
    printed below the figure (Jones et al., 2016; Matthews et al., 2009; Zickfeld et al.,
    2016; Keller et al., 2018 all follow this). The notebook still shows a title on screen so
    the reader knows what they are looking at, so the title is blanked for the written file
    and restored afterwards. Pass keep_title=True for a figure that is not going into the
    report.
    """
    if not SAVE:
        return None
    if _section is None:
        raise RuntimeError('call fig_section("..") before save()')
    d = os.path.join(FIGROOT, _notebook, _section)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name + '.png')

    # --- report readiness check: every axis that carries data needs both labels.
    #     Reported, never fixed silently -- a wrong label is worse than a missing one.
    _missing = []
    for k, ax in enumerate(fig.get_axes()):
        bb = ax.get_position()
        if bb.width < 0.05 or bb.height < 0.05:
            continue                       # colourbar or spacer, not a data panel
        if not ax.get_xlabel().strip():
            _missing.append(f'panel {k+1}: no x label')
        if not ax.get_ylabel().strip():
            _missing.append(f'panel {k+1}: no y label')
    if _missing:
        print(f'  [save] {name}: ' + '; '.join(_missing))


    sup = getattr(fig, '_suptitle', None)
    txt = sup.get_text() if (sup is not None and not keep_title) else None
    if txt is not None:
        sup.set_text('')

    # Panel titles come out too. Verified against Jones et al. (2016): the panel
    # descriptions live in the caption, keyed by letter -- 'Figure 3. ... (a) RCP2.6 CO2
    # concentration pathway; (b) total carbon flux ...' -- and the plot carries only the
    # letters. A title inside the panel duplicates the caption and reads as a slide.
    # ⚠️ 8 August, corrected 10 August. The original loop read ax.get_title(), which returns
    # the CENTRE title only. style() writes its heading with loc='left', so on a multi-panel
    # figure the heading was taken out by _panel_letters (which does read loc='left') but on
    # a SINGLE-panel figure _panel_letters returns early and the heading was written into the
    # file -- Figures 7, 17 and C15 each went out with a sentence sitting on the plot.
    #
    # The first repair cleared all three locations here, before _panel_letters ran. That was
    # worse: _panel_letters keeps a short identifier off the panel title ('Fossil', 'SSP5-8.5')
    # and re-stamps it after the letter, so clearing the titles first left every panel in the
    # report with a bare '(a)' and no identifier at all. _panel_letters therefore runs FIRST,
    # and only the panels it did not touch are cleared here.
    restore = None if keep_title else _panel_letters(fig, letters=letters)
    _handled = {id(a) for a, _l, _c in (restore or [])}
    _titles = []
    if not keep_title:
        for _ax in fig.get_axes():
            if id(_ax) in _handled:
                continue
            _tt = {loc: _ax.get_title(loc=loc) for loc in ('left', 'center', 'right')}
            if any(_tt.values()):
                _titles.append((_ax, _tt))
                for loc in _tt:
                    _ax.set_title('', loc=loc)
    w0, h0 = fig.get_size_inches()
    # ⚠️ 8 August: the figure is NO LONGER resized before writing.
    #
    # It used to be squeezed to the width of the text block so the 8 pt fonts would come out
    # at 8 pt on the page. That was the wrong trade. tight_layout() had already been run by
    # the notebook at the authored size, and its spacing is stored as a fraction of the
    # figure, so shrinking a 16-inch figure to 6.3 halved every gap while the fonts stayed
    # where they were. Endpoint labels landed on the next panel's axis label, the top row's
    # 'Year' landed on the bottom row's title, and free-floating notes crossed their legends.
    # Re-running tight_layout afterwards repaired the collisions but left the panels
    # cramped and the proportions wrong.
    #
    # The file is now written exactly as the notebook draws it, which is the version that was
    # always correct on screen. Fitting it to the page is done in Word at assembly, where a
    # figure that will not fit legibly is a signal to split it rather than to squash it.
    if w0 > FIG_W + 0.01:
        _oversize.add(f'{_notebook}/{_section}/{name}')
    # Nothing is relaid out any more -- the notebook's own tight_layout() is correct at the
    # size the file is written. Two smaller repairs still apply, because both are true at any
    # size: endpoint labels that land on top of one another where lines converge, and the
    # opaque axes background of the next panel painting over a label that overhangs into it.
    _sp = None
    if not keep_title and relayout:
        _moved = _spread_endpoints(fig)
        _patches = [(a, a.patch.get_visible()) for a in fig.get_axes()]
        for a, _ in _patches:
            a.patch.set_visible(False)
    else:
        _moved, _patches = [], []
    try:
        fig.savefig(p, dpi=DPI, bbox_inches='tight', facecolor='white')

        # report-ready copy, filed by destination so assembly never has to guess
        rd = stem = None
        if dest in ('body', 'appendix'):
            rd = os.path.normpath(os.path.join(REPORTROOT, dest))
            os.makedirs(rd, exist_ok=True)
            stem = (f'{fignum}_' if fignum else '') + name
            fig.savefig(os.path.join(rd, stem + '.png'), dpi=DPI, bbox_inches='tight')
        if not keep_title and relayout:      # relayout=False marks a hand-laid heat map
            _write_panels(fig, d, name, restore, rd, (stem + '_') if stem else None)
        if SAVE_PDF:
            fig.savefig(os.path.join(d, name + '.pdf'), bbox_inches='tight', facecolor='white')
    finally:
        for _a, _vis in _patches:
            _a.patch.set_visible(_vis)
        for _ann, _xy in _moved:
            _ann.xyann = _xy
        if _sp is not None:
            fig.subplots_adjust(**_sp)
        fig.set_size_inches(w0, h0)
        if txt is not None:
            sup.set_text(txt)
        for _ax, _tt in _titles:
            for loc, s in _tt.items():
                _ax.set_title(s, loc=loc)
        if restore:
            for ax, left, centre in restore:
                ax.set_title(left, loc='left')
                ax.set_title(centre, loc='center')
    return p


def _write_panels(fig, d, name, restore, rd=None, stem=None):
    """Also write each panel on its own, cropped to its own labels and legend.

    A four-panel figure at the size it is drawn is 19 inches wide and cannot go on a 160 mm
    page as one image. Writing the panels separately lets the assembly place them side by
    side, or two-up, or on separate pages, and choose the scale for each -- decisions that
    belong to the page, not to the plotting code. The panel letter is left off: the filename
    carries it, and the letter on the page is added where the panels are finally arranged.
    """
    panels = []
    for a in fig.get_axes():
        bb = a.get_position()
        if bb.width < 0.05 or bb.height < 0.05:
            continue
        if a.get_label() == '<colorbar>' or getattr(a, '_colorbar', None) is not None:
            continue
        panels.append((round(-bb.y1, 3), round(bb.x0, 3), a))
    # 2 to 6 panels is the range where splitting helps. A single panel needs no split, and
    # the heat-map grids are dozens of cells that are only meaningful as one image.
    if not 2 <= len(panels) <= 6:
        return []
    panels.sort(key=lambda t: (t[0], t[1]))
    if restore:                                # take the (a)(b)(c) stamps off first
        for a, left, centre in restore:
            a.set_title('', loc='left')
            a.set_title('', loc='center')
    written = []
    for i, (_, _, a) in enumerate(panels):
        try:
            bb = a.get_tightbbox().transformed(fig.dpi_scale_trans.inverted()).expanded(1.03, 1.03)
        except Exception:
            continue
        suffix = chr(97 + i)
        # only into the report folder: the working folder already holds the combined figure,
        # and writing every panel twice at this size doubles the run time for no gain
        target = os.path.join(rd, f'{stem}{suffix}.png') if rd else \
                 os.path.join(d, f'{name}_{suffix}.png')
        fig.savefig(target, dpi=DPI, bbox_inches=bb, facecolor='white')
        written.append(suffix)
    if restore:                                # put the stamps back for the combined copy
        for i, (a, left, centre) in enumerate(restore):
            a.set_title(f'({chr(97 + i)})', fontsize=10, fontweight='normal', loc='left')
    return written


def _spread_endpoints(fig, min_gap_pt=9.5):
    """Pull apart endpoint labels that land on top of one another.

    `endpoint()` writes each value at its own last data point, so wherever lines converge --
    the three CDR types at 2100 on a low-emission pathway, for instance -- the labels stack
    and none of them can be read. Nudge them vertically at the size the figure is actually
    written, keeping their order, and return what to undo afterwards.
    """
    try:
        fig.canvas.draw()                      # a renderer is needed for display coords
    except Exception:
        return []
    moved, dpi = [], fig.dpi
    gap = min_gap_pt * dpi / 72.0
    for ax in fig.get_axes():
        anns = [t for t in ax.texts if getattr(t, '_paf_endpoint', False)]
        if len(anns) < 2:
            continue
        items = []
        for a in anns:
            try:
                items.append([a, float(ax.transData.transform(a.xy)[1])])
            except Exception:
                pass
        items.sort(key=lambda t: t[1])
        orig = [y for _, y in items]
        for i in range(1, len(items)):         # push each one clear of the one below it
            if items[i][1] - items[i - 1][1] < gap:
                items[i][1] = items[i - 1][1] + gap
        spread = [y for _, y in items]
        if spread == orig:
            continue                           # nothing overlapped
        # keep the block centred where it started, so labels do not all drift upwards
        shift = sum(spread) / len(spread) - sum(orig) / len(orig)
        for (a, ynew), y0 in zip(items, orig):
            ox, oy = a.xyann
            moved.append((a, (ox, oy)))
            a.xyann = (ox, oy + (ynew - shift - y0) * 72.0 / dpi)
    return moved


def _panel_columns(fig):
    """How many panels sit side by side in the widest row."""
    xs = {}
    for a in fig.axes:
        if a.get_label() == '<colorbar>' or not a.get_visible():
            continue
        b = a.get_position().bounds
        if b[2] < 0.05 or b[3] < 0.05:
            continue
        xs.setdefault(round(b[1], 2), set()).add(round(b[0], 3))
    return max((len(v) for v in xs.values()), default=1)


def report_figure_sizes():
    """List the figures that cannot be printed inside the 160 mm text block."""
    if not _oversize:
        print('every figure fits the 160 mm text block at a legible size')
        return
    print(f'{len(_oversize)} figure(s) too wide for the text block at 8 pt '
          f'-- appendix, rotated, or fewer panels:')
    for f in sorted(_oversize):
        print('   ', f)


def _panel_letters(fig, letters=True):
    """Stamp (a), (b), (c) ... on each panel in reading order, journal style.

    Keller et al. (2018) and Zickfeld et al. (2016) identify panels by letter and put the
    description in the caption. Any short identifier already on the panel is kept after the
    letter, so a scenario grid reads '(a) SSP1-1.9'. Returns what to restore afterwards, so
    the notebook keeps the titles it had on screen.
    """
    axs, seen = [], set()
    for a in fig.axes:
        if a.get_label() == '<colorbar>' or not a.get_visible():
            continue
        if getattr(a, '_colorbar', None) is not None:
            continue
        bb = tuple(round(v, 4) for v in a.get_position().bounds)
        if bb[2] < 0.05 or bb[3] < 0.05:      # a colour bar or a spacer, not a panel
            continue
        if bb in seen:            # twin axis sharing a frame — one letter per frame
            continue
        seen.add(bb)
        axs.append(a)
    if len(axs) < 2:              # a single panel needs no letter
        return None
    axs.sort(key=lambda a: (-round(a.get_position().y1, 3), round(a.get_position().x0, 3)))
    restore = []
    for i, a in enumerate(axs):
        left, centre = a.get_title(loc='left'), a.get_title(loc='center')
        restore.append((a, left, centre))
        t = (left or centre or '').strip()
        # A short identifier stays on the panel ('SSP5-8.5', 'start year'); a descriptive
        # heading does not — that sentence belongs in the caption.
        keep = t if (len(t) <= 14 and not any(ch in t for ch in '-,\u2013\u2014') or
                     t.startswith('SSP')) else ''
        a.set_title('', loc='center')
        stamp = f'({chr(97 + i)})' if letters else ''
        if keep:
            stamp = f'{stamp}  {keep}'.strip()
        a.set_title(stamp, fontsize=10, fontweight='normal', loc='left')
    return restore


def endpoint(ax, x, y, color, fmt='{:.1f}', at=None, dx=4, fontsize=8):
    """Annotate the last finite point of a line (or the value at `at`)."""
    x = np.asarray(x); y = np.asarray(y, float)
    if at is not None:
        sel = np.where(x == at)[0]
        if sel.size == 0 or not np.isfinite(y[sel[0]]):
            return
        i = sel[0]
    else:
        ok = np.where(np.isfinite(y))[0]
        if ok.size == 0:
            return
        i = ok[-1]
    ann = ax.annotate(fmt.format(y[i]), (x[i], y[i]), textcoords='offset points',
                      xytext=(dx, 0), fontsize=fontsize, color=color, va='center',
                      clip_on=False)
    # `save()` spreads these apart where lines converge, and tight_layout reserves room for
    # them so they cannot land on the next panel's axis label. Both need to find them.
    ann._paf_endpoint = True
    return ann


def pct(v, lo=5, hi=95):
    """median, low, high percentiles of an array (NaN-safe)."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return np.median(v), np.percentile(v, lo), np.percentile(v, hi)


def ref_label(**over):
    """Human-readable description of the reference set-up, with overrides."""
    r = dict(REF); r.update(over)
    return (f"{TYPE_LABEL[r['type']]} · {r['size']} GtC/yr · from {r['timing']} · "
            f"{'continuous' if r['mode'] == 'con' else 'pulse'}")


def style(ax, title=None, xlab='Year', ylab=None):
    if title:
        ax.set_title(title, fontsize=10, fontweight='bold', loc='left')
    if xlab:
        ax.set_xlabel(xlab, fontsize=9)
    if ylab:
        ax.set_ylabel(ylab, fontsize=9)
    ax.grid(alpha=.25)
    ax.tick_params(labelsize=8)
    return ax


# ----------------------------------------------------------------------------
# MAGICC 7.6 default parameter values (for comparing against the AR6 ensemble)
# ----------------------------------------------------------------------------
MAGCFG_DEFAULT = os.path.join(V76, 'OpenSoruce', 'run', 'MAGCFG_DEFAULTALL.CFG')


def load_defaults():
    """Scalar parameter defaults parsed straight from MAGCFG_DEFAULTALL.CFG -> {NAME: float}."""
    key = ('magcfg_defaults',)
    if key in _dcache:
        return _dcache[key]
    import re
    out = {}
    with open(os.path.normpath(MAGCFG_DEFAULT), errors='ignore') as f:
        for line in f:
            line = line.split('!')[0]                       # strip trailing comment
            m = re.match(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^,]+),?\s*$', line)
            if not m:
                continue
            name, val = m.group(1).upper(), m.group(2).strip()
            try:
                out[name] = float(val)
            except ValueError:
                pass                                        # strings / arrays: skip
    _dcache[key] = out
    return out


def param_effect(P, ids, outcome, name, q=33):
    """How much the OUTCOME differs between the top and bottom tercile of a parameter,
    as a percentage of the mean outcome.  A robust, non-parametric alternative to a
    correlation coefficient: it needs no linearity assumption and reads in plain words
    ('worlds with a high value of this parameter absorb X % more')."""
    x = np.array([P[i][name] for i in ids], float)
    y = np.asarray(outcome, float)
    if np.ptp(x) < 1e-12 or abs(y.mean()) < 1e-12:
        return np.nan
    lo = y[x <= np.percentile(x, q)].mean()
    hi = y[x >= np.percentile(x, 100 - q)].mean()
    return (hi - lo) / y.mean() * 100.0


# ----------------------------------------------------------------------------
# optional extra Default grid at large CDR sizes (10, 20 GtC/yr)
# ----------------------------------------------------------------------------
# ---- report page geometry -------------------------------------------------
# A4 is 210 x 297 mm; Imperial requires 25 mm margins, so the text block is
# 160 x 247 mm = 6.30 x 9.72 inches. A figure written wider than this is scaled
# down on the page and its 8 pt labels shrink with it, so figures are written at
# the printed size instead and the fonts stay at the size they were set.
# Where report-ready copies are written, split so the Word assembly can pick the right set
# without guessing. Set by save(dest=...): 'body' | 'appendix' | None (working copy only).
REPORTROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          '..', '..', 'Report', 'figures')

FIG_W = 6.30
FIG_H_MAX = 9.20
PANEL_MIN_W = 2.10          # inches; three panels then fit the 160 mm text block exactly.
_oversize = set()           # figures that do not fit the text block at a legible size

SIZES_LARGE = [10, 20]
SIZES_ALL = SIZES + SIZES_LARGE          # [1, 2, 3, 5, 10, 20]


def load_default_all():
    """Default masters with the LARGE (10/20 GtC/yr) grid merged in, if present.

    Returns (masters, have_large). Runs that failed outright are kept as None; use
    `usable()` to screen the ones that hit MAGICC's CO2 floor."""
    key = ('default_all',)
    if key in _dcache:
        return _dcache[key]
    import copy
    out = copy.deepcopy(load_default('v2'))
    have = True
    for t in TYPES:
        p = os.path.join(CACHE_DEFAULT, f'{t}_cdr_default_master_LARGE.pkl')
        if not os.path.exists(p):
            have = False
            continue
        with open(p, 'rb') as f:
            big = pickle.load(f)
        for k, v in big.items():
            if k != 'baseline':
                out[t][k] = v
    _dcache[key] = (out, have)
    return out, have


def usable(run, floor_ppm=10.0, frac_of_start=0.25, rho_floor=0.0):
    """False if a run failed, drove CO2 to a numerical limit, or broke the ocean chemistry.

    Two independent screens (30 Jul meeting: keep what has no bias, scrap what does):

    1. **Atmospheric floor** - at 10-20 GtC/yr the removal can push CO2 toward MAGICC's
       lower limit, where PAF stops being meaningful.
    2. **Ocean carbonate chemistry** - rho (ocean surface pCO2) must stay positive. MAGICC
       gets rho from the Joos et al. (2001) A24 5th-order polynomial in delta-DIC
       (`ocean_surface_partial_pressure.f90` L85-113) with **no bounds check**. One GtC
       removed is about -4.6 umol/kg in the 3D-GFDL mixed layer, so a large *pulse* of DIC
       removal drives delta-DIC thousands of umol/kg negative - far outside anything the
       polynomial was fitted to - and the quintic term takes rho to large negative values
       (down to -1.4e8 ppm at pulse 20 GtC/yr from 2030). A negative partial pressure is
       unphysical, so those runs are dropped. Continuous removal never triggers this: even
       20 GtC/yr only reaches rho = 79 ppm.
    """
    if run is None:
        return False
    c = np.array([run['co2'][y] for y in sorted(run['co2'])], float)
    if not np.all(np.isfinite(c)):
        return False
    if not (c.min() >= floor_ppm and c.min() >= frac_of_start * c[0]):
        return False
    if 'rho' in run:
        r = np.array([run['rho'][y] for y in sorted(run['rho'])], float)
        if not np.all(np.isfinite(r)) or r.min() <= rho_floor:
            return False
    return True


def paf_any(DA, ssp, mode, size, timing, cdr_type, at=2100):
    """PAF at `at` from the merged grid; NaN if the run is missing or unusable."""
    m = DA[cdr_type]
    if (mode, size, timing) not in m:
        return np.nan
    r = m[(mode, size, timing)][ssp]['default']
    if not usable(r):
        return np.nan
    b = dget(m, ssp)
    return (b['co2'][at] - r['co2'][at]) * GTC_PER_PPM / total_cdr(size, timing) * 100.0


def avoided_warming(DA, ssp, cdr_type='fossil', mode='con', size=1, timing=2030, at=2100):
    """Avoided warming in K per 1000 GtC deployed. NaN if the run is screened out.

    Deliberately the same units as the transient climate response to cumulative carbon
    emissions (TCRE), which Matthews et al. (2009) report as 1.0-2.1 (best estimate 1.5)
    degC per trillion tonnes of carbon, so the two are directly comparable. Normalised by
    the same denominator as PAF -- total carbon deployed -- so the two metrics can be put
    side by side.

        avoided warming = [T_baseline(at) - T_CDR(at)] / total_cdr * 1000
    """
    m = DA[cdr_type]
    if (mode, size, timing) not in m:
        return np.nan
    r = m[(mode, size, timing)][ssp]['default']
    if not usable(r):
        return np.nan
    b = dget(m, ssp)
    return (b['temp'][at] - r['temp'][at]) / total_cdr(size, timing) * 1000.0
