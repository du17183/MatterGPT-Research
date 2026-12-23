"""Draw the timing–diversity trade-off and fixed-budget replay counts."""
from pathlib import Path
import csv

import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'P415_final_contribution_decision'
FIGURES = ROOT / 'figures'
mpl.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 8, 'axes.titlesize': 9, 'axes.labelsize': 8, 'legend.fontsize': 7,
    'axes.spines.right': False, 'axes.spines.top': False, 'axes.linewidth': 0.75,
    'legend.frameon': False, 'pdf.fonttype': 42, 'svg.fonttype': 'none',
})


def rows(name):
    with (RESULTS / name).open(newline='') as handle:
        return list(csv.DictReader(handle))


def save_data(name, data):
    with (FIGURES / f'{name}_source.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


def export(fig, name):
    fig.savefig(FIGURES / f'{name}.pdf')
    fig.savefig(FIGURES / f'{name}.svg')
    fig.savefig(FIGURES / f'{name}.png', dpi=600)
    plt.close(fig)


def tradeoff():
    name = 'Fig01_saving_diversity'
    data = [row for row in rows('P415_Strong_Baseline_Results.csv') if row['geometry_relative_lo']]
    columns = ('policy','total_service_effect','geometry_relative_effect','geometry_relative_lo','geometry_relative_hi')
    save_data(name, [{key: row[key] for key in columns} for row in data])
    named = {
        'A0_full': ('Full D4', '#354956', 's'),
        'fixed_K7': ('First 7', '#166B8F', 'o'),
        'A4_E1': ('First 3 unique', '#9C522C', 'D'),
        'R9_E1_ablation': ('Marginal utility + E1', '#694B83', '^'),
    }
    fig, ax = plt.subplots(figsize=(7.20, 3.35), layout='constrained')
    ax.axhline(-5, color='#3B3B3B', linestyle='--', linewidth=0.85, zorder=1)
    ax.text(0.98, .872, 'Diversity guard (−5%)', transform=ax.transAxes, ha='right', va='bottom', fontsize=7)
    handles = {}
    for row in sorted(data, key=lambda row: row['policy'] in named):
        x, y, lo, hi = (100 * float(row[col]) for col in columns[1:])
        label = named.get(row['policy'])
        color = label[1] if label else '#A2ADB4'
        handle = ax.errorbar(x, y, yerr=[[max(0, y-lo)], [max(0, hi-y)]], fmt=label[2] if label else 'o',
                    markersize=4 if label else 2.7, color=color, capsize=2 if label else 1.3,
                    elinewidth=.9 if label else .65, alpha=1 if label else .63, zorder=3 if label else 2)
        if label:
            handles[row['policy']] = handle
    ax.legend([handles[key] for key in named], [v[0] for v in named.values()], loc='lower left', ncols=2)
    ax.set(xlim=(-10, 72), ylim=(-52, 4), xlabel='Reconstruction and evaluation service time saved (%)',
           ylabel='Relative geometric diversity change (%)')
    ax.set_title('Diversity limits the usable service-time savings', loc='left', fontweight='bold')
    export(fig, name)


def budget():
    name = 'Fig02_budget_replay'
    styles = {
        'C0_D01_full': ('C0 + D01 + full D4', '#6B777F', 's', '--'),
        'A0_full': ('C2 + B3 + full D4', '#354956', 'o', '-'),
        'fixed_K7': ('C2 + B3 + first 7', '#166B8F', 's', '-'),
        'A4_E1': ('C2 + B3 + E1', '#9C522C', 'D', ':'),
        'R3_E1_ablation': ('Low-cost first + E1', '#694B83', '^', '--'),
        'R9_E1_ablation': ('Marginal utility + E1', '#326E67', 'v', '-.'),
    }
    data = rows('P415_Fixed_Budget_Results.csv')
    columns = ('policy','budget_s','reasonable_unique','complete_pools','total_targets')
    save_data(name, [{key: row[key] for key in columns} for row in data])
    fig, ax = plt.subplots(figsize=(7.20, 3.30), layout='constrained')
    for policy, (label, color, marker, linestyle) in styles.items():
        selected = sorted((float(row['budget_s']), int(row['reasonable_unique'])) for row in data if row['policy'] == policy)
        x, y = zip(*selected)
        assert len(x) == 3 and x == (76.0, 114.0, 152.0)
        ax.plot(x, y, label=label, color=color, marker=marker, linestyle=linestyle, linewidth=1.15, markersize=3.9)
    ax.set(xlim=(70, 158), ylim=(48, 300), xticks=[76, 114, 152], xlabel='Simulated wall-clock deadline (s)',
           ylabel='Reasonable unique CIFs')
    ax.set_title('Fixed-budget replay on the same 32 targets', loc='left', fontweight='bold')
    ax.legend(loc='upper left', ncols=2)
    export(fig, name)


if __name__ == '__main__':
    tradeoff()
    budget()
