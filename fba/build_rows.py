# Builds the FBA dashboard rows from Amazon's FBA Inventory report
# and applies the restock rules. Output: JSON {rows, meta} for the dashboard.
import sys, json, math, pandas as pd
src = sys.argv[1]; out = sys.argv[2]
d = pd.read_csv(src)
d['_t90'] = d['units-shipped-t90'].fillna(-1)
d = d.sort_values('_t90', ascending=False).drop_duplicates('asin').copy()   # drop alias SKUs of the same ASIN

# Rules (2027 fees): LIL fee below 28 days; storage 3.6x once units pass 180 days
# Agreed Dec 28, 2026: reorder at 40 days, send up to 60 (45 in Oct-Dec), never above 90
FLOOR, REORDER, MAX = 28, 40, 90
# Send-up-to target: 60 days Jan-Sep, 45 days Oct-Dec (storage is 3x then).
# Season is judged ~3 weeks after the snapshot, when a shipment would arrive.
_arrive = pd.to_datetime(str(d['snapshot-date'].iloc[0])) + pd.Timedelta(days=21)
TARGET = 45 if _arrive.month in (10, 11, 12) else 60
RATE = {'0_180': 0.78, '181_270': 2.78, '271_365': 6.68, '366p': 7.68}  # $/cu ft/month Jan-Sep 2027, standard size

def parent(sku, name):
    s = sku.upper(); n = str(name)
    if s.startswith('GM-') or 'GreenMark 4-Piece' in n: return 'GM ' + ('51' if s.endswith('-51') else '71')
    if s.startswith('NM-'): return 'NM ' + s.split('-')[-1]
    if s.startswith('HB-C-'): return 'Core ' + s.split('-')[-1]
    if s.startswith('HB-L-'): return 'Luxe ' + s.split('-')[-1]
    return 'Other'

def n(x): return 0.0 if pd.isna(x) else float(x)
rows = []
for _, r in d.iterrows():
    sku = r['sku']; p = parent(sku, r['product-name'])
    color = sku.split('-')[-2] if sku.startswith(('HB-', 'NM-', 'GM-')) else ''
    t30, t90 = n(r['units-shipped-t30']), n(r['units-shipped-t90'])
    vel = 0.5 * t30 / 30 + 0.5 * t90 / 90
    avail = n(r['available']); inbound = n(r['inbound-quantity'])
    transfer = n(r['fc-transfer']); proc = n(r['Reserved FC Processing'])
    cover = avail + inbound + transfer + proc
    days = cover / vel if vel > 0 else (9999 if cover > 0 else 0)
    u0_90, u91_180 = n(r['inv-age-0-to-90-days']), n(r['inv-age-91-to-180-days'])
    u181_270, u271_365 = n(r['inv-age-181-to-270-days']), n(r['inv-age-271-to-365-days'])
    u366p = n(r['inv-age-366-to-455-days']) + n(r['inv-age-456-plus-days'])
    aged = u181_270 + u271_365 + u366p
    will_age = max(0.0, u91_180 - max(0.0, vel * 90 - aged))   # oldest sell first
    vol = n(r['item-volume'])
    store = vol * ((u0_90 + u91_180) * RATE['0_180'] + u181_270 * RATE['181_270'] + u271_365 * RATE['271_365'] + u366p * RATE['366p'])
    extra = vol * (u181_270 * (RATE['181_270'] - .78) + u271_365 * (RATE['271_365'] - .78) + u366p * (RATE['366p'] - .78))
    disc = p.startswith('GM') or color == 'DR'
    if cover == 0 and vel == 0: status = 'Inactive'
    elif disc: status = 'Sell through'
    elif vel < 0.15 and cover > 0: status = 'No sales'
    elif days < FLOOR: status = 'Send now'
    elif days < REORDER: status = 'Send soon'
    elif aged > 0: status = 'Aged 181+'
    elif days > MAX: status = 'Overstock'
    elif will_age > 0: status = 'Aging soon'
    else: status = 'Healthy'
    send = math.ceil(max(0, TARGET * vel - cover)) if status in ('Send now', 'Send soon') else 0
    action = {
        'Send now': f'Ship {send} units now (target {TARGET} days)',
        'Send soon': f'Plan {send} units in next shipment',
        'Aged 181+': f'Clear {int(aged)} aged units: deal or price cut before Feb 1',
        'Overstock': 'Do not send. Push with ads or a deal',
        'Aging soon': f'Push {int(will_age)} units before they pass 180 days',
        'No sales': 'Do not send. Price cut, ads, or consider removal',
        'Sell through': 'Discontinued line: never restock, sell down',
        'Healthy': 'No action',
        'Inactive': 'No stock, no sales',
    }[status]
    rows.append({
        'sku': sku, 'parent': p, 'brand': p.split()[0], 'color': color, 'status': status, 'action': action,
        'available': int(avail), 'inbound': int(inbound + transfer + proc), 'cover_units': int(cover),
        'sold_30d': int(t30), 'sold_90d': int(t90), 'per_day': round(vel, 2),
        'days_cover': None if days >= 9999 else round(days),
        'send_units': send,
        'age_0_90': int(u0_90), 'age_91_180': int(u91_180), 'age_181_plus': int(aged), 'will_age_90d': int(will_age),
        'amazon_min': None if pd.isna(r['fba-minimum-inventory-level']) else int(r['fba-minimum-inventory-level']),
        'amazon_status': None if pd.isna(r['fba-inventory-level-health-status']) else r['fba-inventory-level-health-status'],
        'cu_ft': round(vol * cover, 1),
        'storage_month_2027': round(store, 2), 'aged_extra_month': round(extra, 2),
        'price': n(r['your-price']), 'lowest_price': n(r['lowest-price-new-plus-shipping']),
    })
code = open(__file__).read()
json.dump({'rows': rows, 'meta': [
    {'label': 'build_rows.py', 'value': code, 'type': 'code', 'lang': 'python'},
    {'label': 'Input', 'value': 'Amazon FBA Inventory report ' + src.split('/')[-1] + ', snapshot ' + str(d['snapshot-date'].iloc[0])}]},
    open(out, 'w'))
df = pd.DataFrame(rows)
print(len(df)); print(df.status.value_counts())
print(df.groupby('parent')[['cover_units','sold_30d','send_units','age_181_plus','will_age_90d','storage_month_2027','aged_extra_month','cu_ft']].sum().round(0).to_string())
print('TOTAL', df[['cover_units','send_units','age_181_plus','storage_month_2027','aged_extra_month','cu_ft']].sum().round(0).to_dict())
print(df[df.status.isin(['Send now','Send soon'])][['sku','per_day','cover_units','days_cover','send_units','amazon_status']].to_string())
