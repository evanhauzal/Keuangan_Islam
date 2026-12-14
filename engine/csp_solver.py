"""Alokasi aset residual; hak hanya boleh berasal dari engine warisan server."""
from ortools.sat.python import cp_model


def distribute_assets(inheritance, original, residual, time_limit=5):
    def error(message):
        return {'status': 'INVALID_INPUT', 'reasons': [message]}

    if inheritance.get('status') != 'SUCCESS' or not inheritance.get('valid'):
        return error('Hasil warisan sukses dan tervalidasi diperlukan.')
    if not isinstance(residual, dict) or residual.get('kewajiban_selesai') is not True:
        return error('Konfirmasi kewajiban telah diselesaikan dan aset residual diperlukan.')
    assets = residual.get('aset')
    if not isinstance(assets, list):
        return error('Daftar aset residual diperlukan.')
    originals = {a['nama']: a for a in original['aset']}
    seen, physical, cash = set(), [], 0
    for a in assets:
        if not isinstance(a, dict): return error('Aset residual tidak valid.')
        name, kind, value = a.get('nama'), a.get('jenis'), a.get('nilai_rupiah')
        if not isinstance(name, str) or name in seen or name not in originals:
            return error('Nama aset residual harus unik dan berasal dari aset awal.')
        source = originals[name]
        if kind != source['jenis'] or type(value) is not int or value < 0 or value > source['nilai_rupiah']:
            return error('Jenis atau nilai residual tidak konsisten dengan aset awal.')
        seen.add(name)
        if kind == 'uang': cash += value
        else:
            if value != source['nilai_rupiah']:
                return error('Aset nonuang harus utuh; penjualan atau perubahan nilai di luar cakupan CSP.')
            physical.append(a)
    net = inheritance['harta_bersih']
    if sum(a['nilai_rupiah'] for a in assets) != net:
        return error('Total aset residual harus sama dengan harta bersih.')
    if 'pembagian_individual' in inheritance or 'ahli_waris' in original:
        individual = inheritance.get('pembagian_individual')
        relatives = original.get('ahli_waris')
        if not isinstance(individual, list) or not individual or not isinstance(relatives, list):
            return error('Hasil pembagian individual tidak lengkap untuk CSP.')
        active = {p['id']: p for p in relatives
                  if p.get('hidup_saat_pewaris_wafat') and p.get('hubungan_keluarga_terverifikasi')
                  and not p.get('penghalang_waris')}
        seen_ids, heirs = set(), []
        for p in individual:
            if not isinstance(p, dict):
                return error('Entri penerima individual tidak valid.')
            pid, rel, nom = p.get('id'), p.get('hubungan'), p.get('nominal')
            if (not isinstance(pid, str) or not pid or pid in seen_ids or
                    pid not in active or active[pid].get('hubungan') != rel or
                    type(nom) is not int or nom < 0):
                return error('ID atau hubungan penerima CSP tidak cocok dengan daftar ahli waris.')
            seen_ids.add(pid)
            if nom > 0:
                heirs.append({'id': pid, 'hubungan': rel, 'nama': f'{pid} ({rel})', 'hak': nom})
        if sum(p['nominal'] for p in individual) != net:
            return error('Total nominal individual tidak sama dengan harta bersih.')
        if (sorted(p['nominal'] for p in individual) !=
                sorted(amount for g in inheritance['pembagian'] for amount in g['nominal_individual'])):
            return error('Rekonsiliasi nominal individual dan kelompok CSP gagal.')
        if 'penerima_ids' in residual:
            expected_ids = residual.get('penerima_ids')
            if (not isinstance(expected_ids, list) or len(expected_ids) != len(seen_ids) or
                    len(set(expected_ids)) != len(seen_ids) or set(expected_ids) != seen_ids):
                return error('ID penerima CSP tidak cocok dengan hasil warisan.')
    else:
        if 'penerima_ids' in residual:
            return error('ID penerima CSP tidak cocok dengan mode agregat.')
        heirs = [{'nama': f"{g['ahli_waris']} {i+1}", 'hak': amount}
                 for g in inheritance['pembagian'] for i, amount in enumerate(g['nominal_individual']) if amount > 0]
    if not heirs or sum(h['hak'] for h in heirs) != net:
        return error('Hak nominal individual tidak konsisten.')
    # CP-SAT expressions use signed 64-bit integers; bound model size and overflow.
    if net > 10**15 or len(heirs) > 100 or len(physical) > 100:
        return {'status': 'OUT_OF_SCOPE', 'reasons': ['Ukuran model CSP melampaui batas prototipe.']}
    model = cp_model.CpModel()
    x = [[model.new_bool_var(f'a{i}_h{j}') for j in range(len(heirs))] for i in range(len(physical))]
    money = [model.new_int_var(0, cash, f'u{j}') for j in range(len(heirs))]
    for row in x: model.add_exactly_one(row)
    model.add(sum(money) == cash)
    for j, heir in enumerate(heirs):
        model.add(sum(a['nilai_rupiah'] * x[i][j] for i, a in enumerate(physical)) + money[j] == heir['hak'])
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 1
    result = solver.solve(model)
    status = solver.status_name(result)
    if status not in ('OPTIMAL', 'FEASIBLE'):
        return {'status': status, 'reasons': ['Tidak ada solusi terbukti.' if status == 'INFEASIBLE' else 'Solver belum membuktikan solusi atau model tidak valid.'],
                'saran': 'Penjualan, kepemilikan bersama, atau kompensasi memerlukan persetujuan ahli waris; tidak dialokasikan otomatis.'}
    allocations = []
    for j, h in enumerate(heirs):
        allocated = [a for i, a in enumerate(physical) if solver.value(x[i][j])]
        allocations.append({**h, 'aset': allocated, 'uang': solver.value(money[j]),
                            'total': sum(a['nilai_rupiah'] for a in allocated) + solver.value(money[j])})
    return {'status': status, 'alokasi': allocations, 'uang_tersedia': cash, 'harta_bersih': net}
