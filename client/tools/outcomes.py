"""Validate mirrored skirmishes and publish the measurements alongside the tuning table."""
import csv
from functools import lru_cache
from pathlib import Path
import re
from statistics import mean
from PIL import Image, ImageFont, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / 'analysis'
HEROES = range(7)
ALL_NAMES = re.search(r'heroes=new string\[\]\{([^}]+)', (ROOT / 'client/src/Battle.zan').read_text('utf-8'))[1].replace('"', '').split(',')
NAMES = ALL_NAMES[:7]
EXPEDITION = ((1, 72), (1, 132), (1, 192), (5, 150))
STANDARD = ((1, 72), (1, 132), (1, 192), (3, 144))
SPREAD = ((1, 100), (1, 165), (1, 230), (3, 184))
TEAMS = tuple((size, 150) for size in range(2, 6))


def load(path, layout=STANDARD, heroes=HEROES):
    scenarios = {(size, a, b, gap, gear) for a in heroes for b in heroes if a != b
                 for size, gap in layout for gear in (0, 1)}
    with path.open(encoding='utf-8-sig') as inp:
        rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(inp)]
    keys = {tuple(r[k] for k in ('size', 'a', 'b', 'gap', 'gear')) for r in rows}
    if len(rows) != len(scenarios) or keys != scenarios:
        raise ValueError(f'Invalid mirrored matchups in {path}')
    for r in rows:
        if not 0 < r['ticks'] <= 400 or any(not 0 <= r[k] <= 1000*r['size'] for k in ('hpA', 'hpB')):
            raise ValueError(r)
    return rows


def margin(rows, hero, size, gear, opponent=None):
    # HP fields are sums of per-hero fractions in thousandths.
    return mean((r['hpA'] - r['hpB']) * (1 if r['a'] == hero else -1) / (10*size)
                for r in rows if r['size'] == size and gear == r['gear']
                and hero in (r['a'], r['b']) and (opponent is None or opponent in (r['a'], r['b'])))


def overview(before, after):
    img = Image.new('RGB', (1440, 888), '#091B2A')
    d = ImageDraw.Draw(img)
    gold, fog, light = '#F7CD84', '#AAC5D2', '#F5F7FA'
    @lru_cache(None)
    def font(size, bold):
        return ImageFont.truetype('C:/Windows/Fonts/msyh' + ('bd' if bold else '') + '.ttc', size)
    def text(x, y, value, size=22, color=light, bold=False, anchor='lm'):
        d.text((x, y), value, font=font(size, bold), fill=color, anchor=anchor)
    text(56, 53, '潮汐双塔   /   英雄单挑平衡测试', 36, gold, True)
    text(1384, 53, 'T I D E W A R D     /     01    对位分析', 19, fog, anchor='rm')
    text(56, 109, '平均剩余生命比例差（百分点）      正值表示领先，负值表示落后。每名英雄每档装备换边交手 36 场。', 22, fog)
    for offset, heading in ((302, '空装'), (867, '满装')):
        text(offset, 173, heading, 27, light, True)
        text(offset+152, 173, '调整前', 19, fog, anchor='mm')
        text(offset+288, 173, '调整后', 19, gold, anchor='mm')
        text(offset+431, 173, '零线', 18, fog, anchor='mm')
    for i, name in enumerate(NAMES):
        y = 241+i*77
        d.rounded_rectangle((42,y-36,1398,y+36), 7, fill=('#102C3E','#0F2536')[i%2])
        with Image.open(ROOT/f'client/assets/hero{i}.png') as icon:
            icon = ImageOps.fit(icon.convert('RGB'),(58,58))
            mask = Image.new('L',icon.size); ImageDraw.Draw(mask).ellipse((0,0,57,57),fill=255)
            img.paste(icon,(61,y-29),mask)
        text(141,y,name,23,light,True)
        for gear, x in enumerate((302,867)):
            old, new = (margin(data,i,1,gear) for data in (before,after))
            shade = '#50DEC4' if new > 0 else '#FF9A88'
            text(x+152,y,f'{old:+.1f}',25,fog,anchor='mm')
            text(x+288,y,f'{new:+.1f}',26,shade,True,'mm')
            mid=x+431
            d.line((mid,y-25,mid,y+25),fill='#ABC6D0',width=2)
            for value,dy,color in ((old,-8,'#7490A1'),(new,8,shade)):
                l,r = sorted((mid,mid+round(value*1.60)))
                d.rectangle((l,y+dy-4,r,y+dy+4), fill=color)
    text(56,786,'标准 AI    /    1 级    /    起始距离 72、132、192    /    最长 8 秒或一方阵亡    /    每版 252 场单挑',21,gold)
    text(56,837,'固定短战只衡量生命交换，不代表整局胜率。另有每版 84 场三人团战，阵容与逐对数据见报告。',21,fog)
    img.save(ROOT/'preview/balance.png')


def match_totals(path):
    with path.open(encoding='utf-8-sig') as inp:
        rows = [{key: int(value) for key, value in row.items()} for row in csv.DictReader(inp)]
    expected = {(n, level, mode) for n in range(3, 6) for level in (1, 2) for mode in (1, 2, 3)}
    if len(rows) != len(expected) or {(r['size'], r['level'], r['mode']) for r in rows} != expected:
        raise ValueError(f'Incomplete match survey in {path}')
    siege_fields = ('towerLocks', 'earlyLocks', 'markedLocks', 'siegeShots')
    if path in (REPORT/'pre-defense.csv', REPORT/'pre-tonics.csv'):
        for r in rows:
            for field in siege_fields:
                r.setdefault(field, 0)
    for r in rows:
        if (min(r.values()) < 0 or r['winner'] not in (1, 2) or not 0 < r['ticks'] <= 26000
                or r['waves'] + r['isolated'] > r['pressure']
                or r['unmet'] > r['waves'] or r['unsupported'] > r['isolated']
                or r['empty'] + r['stacked'] > r['pressure']
                or r['unmet'] + r['unsupported'] > r['empty']
                or any(field not in r for field in siege_fields)
                or r['earlyLocks'] > r['towerLocks']
                or r['markedLocks'] > r['towerLocks']):
            raise ValueError(f'Invalid match in {path}: {r}')
    return {key: sum(row[key] for row in rows) for key in rows[0]}


def pace_rows(path, sizes=(3,5)):
    with path.open(encoding='utf-8-sig') as inp:
        rows = [{key: int(value) for key, value in row.items()} for row in csv.DictReader(inp)]
    expected = {(p, n, s) for p in range(3) for n in sizes for s in (1, 2, 3)}
    if len(rows) != len(expected) or {(r['tempo'], r['size'], r['script']) for r in rows} != expected:
        raise ValueError(f'Incomplete pace survey in {path}')
    for r in rows:
        season=1+2*r['tempo']
        if (r['winner'] not in (1, 2) or not 0 < r['seconds'] <= 240*season+250
                or not 0 < r['firstTowerTick'] <= r['exposedTick'] <= r['endTick']
                or r['endTick']//50 != r['seconds'] or r['coreHP'] != 1800*season
                or r['tideKill'] not in (0,1) or not 0 <= r['erosionHP'] <= r['coreHP']):
            raise ValueError(f'Invalid match in {path}: {r}')
        pulses=max(0,r['endTick']//50-max(240*season,r['exposedTick']//50+1)+1)
        missing=pulses*24*season-r['erosionHP']
        if (r['tideKill'] and (not pulses or r['endTick']%50 or not 0<=missing<24*season)
                or not r['tideKill'] and missing):
            raise ValueError(f'Invalid tide damage in {path}: {r}')
    return rows

def pacing(rows):
    def clock(seconds):
        m, s = divmod(round(seconds), 60)
        return f'{m}:{s:02d}'
    for mode, name in enumerate(('极速', '标准', '经典')):
        durations = [r['endTick']/50 for r in rows if r['tempo'] == mode]
        yield [name, clock(240*(1+2*mode)), clock(mean(durations)), clock(min(durations)), clock(max(durations))]

def siege_summary(label, rows):
    for size in (3,5,None):
        games=[r for r in rows if size is None or r['size']==size]
        before=sum(r['endTick']<12000*(1+2*r['tempo']) for r in games)
        yield [label, f'{size}v{size}' if size else '合计', str(len(games)), str(before),
               str(sum(r['tideKill'] for r in games)),
               f"{mean(r['erosionHP']/r['coreHP'] for r in games):.1%}",
               str(sum(r['winner']==1 for r in games))]

def push_summary(label, games):
    for r in games:
        if any(not 0<=r[k]<=r['windows'] for k in ('botAttack','fortDamage')):
            raise ValueError(f'Invalid push window in {label}: {r}')
    def ratio(key):
        n=sum(r['windows'] for r in games)
        hits=sum(r[key] for r in games)
        return f'{hits}/{n}（{hits/n:.1%}）' if n else '—'
    early=sum(r['endTick']<12000*(1+2*r['tempo']) for r in games)
    return [label,len(games),ratio('botAttack'),ratio('fortDamage'),early,
            f"{mean(r['erosionHP']/r['coreHP'] for r in games):.1%}",sum(r['tideKill'] for r in games)]


def crown_pairs(path, lane):
    with path.open(encoding='utf-8-sig') as inp:
        rally=[{k:int(v) for k,v in r.items()} for r in csv.DictReader(inp)]
    def key(r):
        return r['group'],r['tempo'],r['size'],r['script']
    baseline={key(r):r for r in lane if r['tempo']}
    if len(baseline)!=36 or len(rally)!=36 or {key(r) for r in rally}!=set(baseline):
        raise ValueError('Incomplete crown pairs')
    for r in lane+rally:
        start,end,side=r['crownSpawn'],r['crownKill'],r['crownTeam']
        if (min(r.values())<0 or r['winner'] not in (1,2) or side not in (0,1,2)
                or not 0<r['endTick']<=(12000*(1+2*r['tempo'])+12500)
                or (start and (not r['tempo'] or not 6000*(1+2*r['tempo'])<=start<=r['endTick']))
                or (not start and (r['blueHits'] or r['redHits'] or end))
                or (end and (not start<=end<=r['endTick'] or not side))
                or (not end and (side or r['crownStrikes']))
                or (side and not r['blueHits' if side==1 else 'redHits'])
                or not 0<=r['botStrikes']<=r['crownStrikes']
                or r['tideKill'] not in (0,1)
                or (r['tideKill'] and (r['endTick']%50 or r['endTick']<12000*(1+2*r['tempo'])))
                or (r['tempo'] and start!=baseline[key(r)]['crownSpawn'])):
            raise ValueError(f'Invalid or mismatched crown result: {r}')
    return list(baseline.values()),rally


def crown_summary(label, rows):
    for size in (3,5,None):
        games=[r for r in rows if not size or r['size']==size]
        kills=[r for r in games if r['crownKill']]
        yield [label,f'{size}v{size}' if size else '合计',len(games),len(kills),
               sum(min(r['blueHits'],r['redHits'])>0 for r in games),
               sum(r['crownTeam']==1 for r in games),sum(r['crownStrikes']>0 for r in games),
               f"{mean((r['crownKill']-r['crownSpawn'])/50 for r in kills):.1f}" if kills else '—',
               sum(r['winner']==1 for r in games)]


def escort_history(passive, active):
    with (REPORT/'pre-convoy-crown.csv').open(encoding='utf-8-sig') as inp:
        old=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(inp)]
    def key(r):
        return r['active'],r['group'],r['tempo'],r['size'],r['script']
    current=[dict(r,active=i) for i,group in enumerate((passive,active)) for r in group]
    prior={key(r):r for r in old}
    if len(old)!=72 or len(prior)!=72 or set(prior)!={key(r) for r in current}:
        raise ValueError('Mismatched escort scenarios')
    for r in current:
        base=prior[key(r)]
        if (any(r[k]!=base[k] for k in ('crownSpawn','crownKill','crownTeam','blueHits','redHits'))
                or not 0<=base['botStrikes']<=base['crownStrikes'] or base['tideKill'] not in (0,1)):
            raise ValueError(f'Different pre-escort conditions: {r}')
    return old,current


def escort_totals(label, games):
    return [label,len(games),sum(r['crownStrikes']>0 for r in games),
            sum(r['botStrikes']>0 for r in games),sum(r['botStrikes'] for r in games),
            sum(r['endTick']<12000*(1+2*r['tempo']) for r in games),
            sum(r['tideKill'] for r in games),f"{mean(r['endTick']/50 for r in games):.1f}",
            sum(r['winner']==1 for r in games)]


def breach_pairs(path, regular):
    def key(r):
        return tuple(r[k] for k in ('alt','active','group','tempo','size','script'))
    matched={key(dict(r,alt=0)):r for r in regular}
    expected={(alt,active,group,tempo,size,script)
              for alt in (0,1) for active in (0,1) for group in range(4)
              for tempo in (1,2) for size in ((5,) if group>=2 else ((4,) if alt else (3,5)))
              for script in (1,2,3)}
    def read(source, current):
        with source.open(encoding='utf-8-sig') as f:
            rows=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(f)]
        if len(rows)!=len(expected) or {key(r) for r in rows}!=expected:
            raise ValueError(f'Incomplete core survey: {source}')
        for r in rows:
            season=1+2*r['tempo']
            pulses=max(0,r['endTick']//50-max(240*season,r['exposed']//50+1)+1)
            remainder=pulses*24*season-r['erosion']
            if (not 0<r['exposed']<=r['endTick'] or r['winner'] not in (1,2)
                    or r['cap']!=1800*season or not 0<=r['erosion']<=r['cap']
                    or r['tideKill'] not in (0,1)
                    or (r['tideKill'] and (not pulses or r['endTick']%50 or not 0<=remainder<24*season))
                    or (not r['tideKill'] and remainder)):
                raise ValueError(f'Invalid core loss: {r}')
            if not current:
                continue
            if (r['lastRole'] not in (0,2,3,4) or (r['lastRole']==0)!=bool(r['tideKill'])
                    or not 0<=r['heroLoss']<=r['cap']-r['erosion']):
                raise ValueError(f'Invalid core finisher: {r}')
            if not r['alt']:
                other=matched[key(r)]
                if (any(other[k]!=r[k] for k in ('winner','endTick','tideKill'))
                        or other.get('erosionHP',r['erosion'])!=r['erosion']
                        or other.get('exposedTick',r['exposed'])!=r['exposed']):
                    raise ValueError(f'Core survey differs from pace or crown run: {r}')
        return rows
    return read(REPORT/'pre-breach.csv',False),read(path,True)


def breach_totals(label, rows):
    return [label,len(rows),sum(r['endTick']<12000*(1+2*r['tempo']) for r in rows),
            sum(r['tideKill'] for r in rows),f"{mean(r['erosion']/r['cap'] for r in rows):.1%}",
            f"{mean((r['endTick']-r['exposed'])/50 for r in rows):.1f}",
            f"{mean(r['endTick']/50 for r in rows):.1f}",sum(r['winner']==1 for r in rows)]


def publish():
    before = load(REPORT/'baseline.csv')
    measured = ROOT/'build/current.csv'
    after = load(measured)
    spread = ROOT/'build/spread.csv'
    teams = ROOT/'build/teams.csv'
    rounds = [('常规', load(REPORT/'pre-formation.csv'), after),
              ('分散', load(REPORT/'pre-formation-spread.csv', SPREAD), load(spread, SPREAD)),
              ('轮换', load(REPORT/'pre-formation-teams.csv', TEAMS), load(teams, TEAMS))]
    lines = ['# 潮汐双塔 · AI 换边交锋报告', '',
             '当前版包含 1680 场十五人英雄池交锋和 1008 场原七人回归测试，另测守塔与三档对局节奏。短战由标准 AI 双方换边，每人一条命，最多 8 秒，一方全灭即停。短战双方开放全部技能，移除兵线、关闭潮珠，期间不买装备。完整对局按等级学习技能。', '',
             '每名英雄按剩余生命除以上限计算，阵亡记零，不计剩余护盾。取双方队内平均值之差，换边后统一为行方视角，单位为百分点。每对不同英雄在每档装备下单挑 6 场，不测镜像对位。正值表示行方占优。短战不能单独推断 AI 的贡献或整局胜率。', '']
    def table(header, rows):
        lines.extend(['| '+' | '.join(header)+' |', '|---|'+'---:|'*(len(header)-1)])
        lines.extend('| '+' | '.join(str(v) for v in row)+' |' for row in rows)
        lines.append('')
    expedition = ROOT/'build/expedition.csv'
    pace = ROOT/'build/pace.csv'
    roster = range(15)
    if len(set(ALL_NAMES)) != 15 or len(ALL_NAMES) != 15:
        raise ValueError('Expected 15 distinct heroes')
    first, final = [load(p, EXPEDITION, roster) for p in (REPORT/'expedition-draft.csv', expedition)]
    lines += ['## 十五名英雄 · 远征队数值调整', '',
              '每版 1260 场单挑与 420 场 5v5。单挑起始距离为 72、132、192，每名英雄每档装备交手 84 场。'
              '团战起始距离为 150，队员间距为 64，从首发序号开始每次加 4、对 15 取余，组成 15 套固定队。每队每档打 28 场。'
              '满装为三件主动装备，不含长局铭刻。', '',
              '先按英雄或阵容对所有对手求平均，再比较这些均值的最大绝对值和绝对值均值。数值越小，整体生命交换越接近。', '']
    rows = []
    for size in (1, 5):
        for gear, label in enumerate(('空装','满装')):
            values = [[abs(margin(data, i, size, gear)) for i in roster] for data in (first, final)]
            rows.append([f'{size}v{size} {label}', *(f'{fn(v):.1f}' for fn in (max, mean) for v in values)])
    table(['场景','初版最大偏差','当前最大偏差','初版平均绝对差','当前平均绝对差'], rows)
    lines += ['比较两档装备的差距时，请同时看最大偏差与平均绝对差。'
              '团战列反映整支固定队的表现，无法把差距归因到单个英雄。调参使用过这些场景，仍需用其他阵容和真人对局检验。', '']
    table(['英雄 / 队伍首发','空装单挑','满装单挑','空装 5v5','满装 5v5'],
          [[name, *(f'{margin(final, i, n, g):+.1f}' for n in (1, 5) for g in (0, 1))] for i,name in enumerate(ALL_NAMES)])
    lines += ['[初版记录](expedition-draft.csv) · [当前记录](expedition.csv) · [交锋脚本](../client/tests/Balance.zan)', '',
              '## 三档节奏 · 完整对局', '',
              '标准难度，每档各用三套玩家指令打 3v3 与 5v5，共六局。表中时间按分、秒显示，涨潮时刻只控制建筑侵蚀。极速六局与下方守塔测试部分重合。', '']
    expert=ROOT/'build/pace-expert.csv'
    normal=pace_rows(pace)
    table(['节奏','开始涨潮','平均时长','最短','最长'], pacing(normal))
    labels=['常规标准','常规高手','追加标准','追加高手']
    suffixes=['','-expert','-extra','-extra-expert']
    lane=[];previous=[];sources=[]
    for i,suffix in enumerate(suffixes):
        sizes=(5,) if i>=2 else (3,5)
        old=REPORT/f'pre-crown{suffix}.csv'
        curr=ROOT/f'build/pace{suffix}.csv'
        previous.extend(pace_rows(old,sizes))
        lane.extend(dict(r,group=i) for r in pace_rows(curr,sizes))
        sources.append(f'{labels[i]} [加入前]({old.name}) / [当前]({curr.name})')
    crown=ROOT/'build/crown.csv'
    passive,active=crown_pairs(crown,lane)
    old_convoy,current_convoy=escort_history(passive,active)
    breach=ROOT/'build/breach.csv'
    prior,latest=breach_pairs(breach,current_convoy)
    lines += ['## 核心暴露后的推进','',
              '两版各跑 120 局。常规组沿用下文 72 局长局。追加组另选首发，含 24 局 4v4 和 24 局 5v5。两组各半数推线、半数主动争夺。两组都参与了方案选择，不能据此推断真人胜率。','',
              '「暴露后秒数」从败方最后一座外塔倒下算到核心被摧毁。「涨潮占比」按局计算败方核心由涨潮扣除的生命比例再取平均。涨潮造成最后一击时，只计实际扣除的生命。','']
    table(['样本与版本','局数','涨潮前结束','涨潮击破','涨潮占比','暴露后秒数','平均时长（秒）','苍潮获胜'],
          [breach_totals(label+' · '+version,[r for r in rows if mode==2 or r['alt']==mode])
           for mode,label in enumerate(('常规','追加','合计'))
           for version,rows in [('上版',prior),('当前',latest)]])
    lines += [f"当前 120 局的最后一击中，英雄完成 {sum(r['lastRole']==2 for r in latest)} 次，兵线完成 {sum(r['lastRole'] in (3,4) for r in latest)} 次，涨潮完成 {sum(r['tideKill'] for r in latest)} 次。",'',
              '[上版记录](pre-breach.csv) · [当前记录](breach.csv) · [对局脚本](../client/tests/CrownSurvey.zan)。`alt` 为 1 表示追加阵容，`heroLoss` 记录英雄对败方核心的有效伤害，`lastRole` 依次用 0、2、3、4 表示涨潮、英雄、近战兵和远程兵。','']
    lines += ['## 潮冠护兵与终局', '',
              '同一套 72 局长局脚本在两版中各跑一次，每版含 24 局 3v3 和 48 局 5v5。逐局核对阵容组、节奏、玩家指令、巨钳出现和击败时刻、归属及双方命中数。每个组都用于比较方案和调试。','',
              '当前版本允许夺冠方在增益期间护送兵线。巨钳已被击败且增益已结束时，从涨潮前 60 秒起双方均可组织护兵。两种情况下都要求己方存活英雄人数至少与对方持平。终局护兵不额外增加伤害。','',
              '「攻城生效」与「AI 命中」按局计，前者要求夺冠方的英雄或小兵在潮冠生效期内至少一次带兵普攻命中建筑，后者只计夺冠方的 AI 英雄。「AI 总次数」累计这些 AI 英雄的强化普攻命中次数。终局统计涵盖整场对局，涨潮击破只计侵蚀造成最后一击。','']
    table(['指令与版本','局数','攻城生效','AI 命中','AI 总次数','涨潮前结束','涨潮击破核心','平均秒数','苍潮获胜'],
          [escort_totals(label+' · '+version,[r for r in data if mode==2 or r['active']==mode])
           for mode,label in enumerate(('持续推线','主动争夺','合计'))
           for version,data in [('护兵前',old_convoy),('当前',current_convoy)]])
    lines += ['[护兵前逐局记录](pre-convoy-crown.csv) 中 `active` 为 1 表示主动争夺，0 表示持续推线。回跑旧版时补记了 `botStrikes` 和主动争夺组的 `tideKill`，其余对局字段已与当时留存的数据核对。当前逐局记录见下节。','']
    lines += ['## 潮冠巨钳争夺', '',
              '从常规标准、常规高手、追加标准和追加高手四组中取标准、经典节奏共 36 局，另用相同阵容再跑 36 局。每对比赛在巨钳出现前操作相同，逐局核对登场时刻。持续推线组沿用原指令。主动争夺组在登场时按一次 G，玩家赶到上游，目标可见后锁定普攻并施放技能，低血量时回撤。巨钳倒下后恢复推线。两组均有 AI 自主争夺。','',
              '「双方命中」指双方都至少伤害过巨钳一次，可能发生在不同时间。「攻城生效」指夺取方在 60 秒内至少有一次带兵普攻命中建筑，含小兵。平均耗时从登场算到击败，单位为秒。苍潮是玩家所在队。','']
    table(['玩家指令','人数','局数','击败巨钳','双方命中','苍潮夺取','攻城生效','平均耗时','苍潮获胜'],
          [row for label,data in [('持续推线',passive),('主动争夺',active)] for row in crown_summary(label,data)])
    lines += ['主动争夺同时改变了玩家走位、技能目标和队友指令，无法单独衡量 G 键的效果。固定脚本的获胜场数只用于对照，不能当作真人胜率。','',
              '下表只比较持续推线指令下的 36 局长局。极速不刷巨钳，另有 18 局用于回归。','']
    table(['版本','局数','平均时长（秒）','涨潮前结束','涨潮击破核心','苍潮获胜'],
          [[label,len(data),f"{mean(r['endTick']/50 for r in data):.1f}",
            sum(r['endTick']<12000*(1+2*r['tempo']) for r in data),sum(r['tideKill'] for r in data),
            sum(r['winner']==1 for r in data)] for label,data in
           [('加入巨钳前',[r for r in previous if r['tempo']]),('加入巨钳后，护兵前',[r for r in old_convoy if not r['active']]),('当前',passive)]])
    lines += [' · '.join(sources),'',
              '[主动争夺记录](crown.csv) · [指令脚本](../client/tests/CrownSurvey.zan)。`group` 从 0 至 3 对应上面四组。`crownSpawn`、`crownKill` 为出现、击败时的模拟步数，每秒 50 步。`crownTeam` 为 1 表示苍潮、2 表示赤礁、0 表示未夺取。`blueHits`、`redHits` 记录两队对巨钳的命中次数，`crownStrikes` 记录攻城增益生效次数。','']
    lines += ['## 5v5 人数优势与推进', '',
              '本节保留加入潮冠巨钳之前的两版对照。从攻城加成开启时开始观察。每当一方比对方多至少两名存活英雄，记录随后 10 秒。若开始观察时已有优势，也记录一次。持续领先只计一次，同一方的观察时段不重叠，涨潮前不足 10 秒时不再开始新观察。比赛提前结束则观察到结束。实际 AI 多一名存活英雄即可考虑推进。', '',
              '统计双方 AI 是否在观察期内对建筑发起普攻，以及敌方建筑是否因任何来源的攻击掉血。两项按观察次数计算，分母会随对局改变。起手可被打断，掉血也可能来自玩家、小兵或更早发出的攻击。侵蚀占比按每局败方核心的涨潮损失占生命上限的比例取平均。', '',
              '常规组沿用下表的标准和高手对局。追加组首发为赤焰炮手对血珊、翠羽灵使对渊戟、霜翎对雷铳。每组每档节奏 3 局。前后版本组内使用相同指令和首发。测试中用过这些对局选方案，各组结果不能直接外推到真人对局。', '']
    push_rows=[];links=[];old_all=[];new_all=[]
    for label,suffix in zip(labels,suffixes):
        prev=REPORT/f'pre-push{suffix}.csv'
        curr=REPORT/f'pre-crown{suffix}.csv'
        old=pace_rows(prev,(5,))
        new=[r for r in pace_rows(curr,(5,) if 'extra' in suffix else (3,5)) if r['size']==5]
        old_all.extend(old);new_all.extend(new)
        push_rows.extend([push_summary(label+' · 旧',old),push_summary(label+' · 新',new)])
        links.append(f'{label} [旧版]({prev.name}) / [新版]({curr.name})')
    push_rows.extend([push_summary('合计 · 旧',old_all),push_summary('合计 · 新',new_all)])
    push_rows.append(push_summary('当前 · 已加入巨钳',[r for r in lane if r['size']==5]))
    table(['组别','局数','AI 普攻建筑','建筑掉血','涨潮前结束','平均侵蚀占比','涨潮击破核心'],push_rows)
    lines += [' · '.join(links),'','记录中 `windows` 为观察次数，`botAttack` 和 `fortDamage` 分别为出现 AI 普攻起手和建筑掉血的次数。','',
              '## 带兵攻城前后', '', '以下保留上一轮带兵攻城更新的历史对照，两版均未加入队友协同推进。','',
              '标准组沿用原来的三套 `Play` 指令。高手组使用 `Siege` 指令，首发分别为霜翎对月桂、烽桥卫对雷铳、星澜对渊戟。组内前后版本使用相同指令和阵容。两组的难度、首发与操作均不同，不能用来单独衡量难度的影响。', '',
              '按败方核心逐局计算涨潮扣除的生命占其生命上限的比例，再取各局平均。最后一次侵蚀只计实际扣血。侵蚀占比不含外塔受损，也不代表移除涨潮后一定会出现的结果。苍潮为脚本操作的一方。每组只有少量固定对局，结果不能推算真人胜率。', '']
    groups=[('标准 · 旧',pace_rows(REPORT/'pre-escort.csv')),('标准 · 新',pace_rows(REPORT/'escort.csv')),
            ('高手 · 旧',pace_rows(REPORT/'pre-escort-expert.csv')),('高手 · 新',pace_rows(REPORT/'escort-expert.csv'))]
    table(['组别','人数','局数','涨潮前结束','涨潮击破核心','平均侵蚀占比','苍潮获胜'],
          [row for label,rows in groups for row in siege_summary(label,rows)])
    lines += ['`firstTowerTick` 与 `exposedTick` 分别记录败方第一座和最后一座塔倒塌的时刻，`endTick` 为结束时刻，每秒 50 步。`seconds` 按整秒截尾，表中时长由步数换算后四舍五入到秒。`erosionHP` 为侵蚀损失，`coreHP` 为核心上限，`tideKill` 为 1 表示侵蚀造成最后一击。', '',
              '[标准旧版](pre-escort.csv) · [标准新版](escort.csv) · [高手旧版](pre-escort-expert.csv) · [高手新版](escort-expert.csv) · [节奏脚本](../client/tests/PaceSurvey.zan)', '']
    survey = ROOT/'build/defense.csv'
    totals = [match_totals(p) for p in
              (REPORT/'pre-defense.csv', REPORT/'pre-tonics.csv', REPORT/'pre-siege.csv', REPORT/'pre-rotation.csv', REPORT/'pre-battery.csv', REPORT/'pre-footwork.csv', survey)]
    lines += ['## 多线守塔与药剂 · 完整对局', '',
              '每版 18 场，3v3、4v4、5v5 分别用标准和高手难度运行三套固定玩家指令。双方 AI 正常购物。'
              '当前版统一近战普攻的接触判定，兵线会尝试绕开停步的友军。各版还存在普攻前摇与技能解锁时机等差异。', '',
              '每 0.5 秒检查双方存活的外塔。塔周围 434 范围内有可见敌方英雄，或射程内有至少两个敌方小兵，即记一次受压采样。'
              '空防指塔周围 490 范围内没有己方存活英雄，包含脚本控制的玩家。百分比按各类采样总数计算。'
              '单辆炮车或单名重甲卫士可以触发 AI 增援，统计仍沿用两兵门槛。连续采样可能来自同一场交战，结果只用于对比这些脚本下的站位与节奏。', '']
    metrics = [('受压时空防', 'empty', 'pressure'), ('仅兵线施压时空防', 'unmet', 'waves'),
               ('一名敌方英雄施压时空防', 'unsupported', 'isolated'),
               ('至少三人守塔且比敌方英雄多两人以上', 'stacked', 'pressure')]
    rows = [[title, *(f"{r[num]/r[den]:.2%}（{r[num]}/{r[den]}）" for r in totals)] for title, num, den in metrics]
    rows.append(['平均局长', *(f"{r['ticks']/50/18:.1f} 秒" for r in totals)])
    table(['指标', '分线守塔前', '分线守塔后，未用药', '攻城改进前', '支援改进前', '持续锁定前', '近战调整前', '当前'], rows)
    lines += [f"本版双方 AI 共使用绯红药剂 {totals[-1]['heals']} 次、疾风药剂 {totals[-1]['haste']} 次。"
              '统计按每个英雄开始药剂冷却的时刻计数。各版本对局长度和兵线分布不同，不能单独推断药剂对胜率的影响。', '',
              '本版攻城统计只记录新的基础攻击起手。塔锁定指防御塔对 AI 英雄开始一次普攻，前期锁定限于开局 210 秒，'
              '带标记锁定指采样时目标带有防御塔仇恨标记，拆塔起手指 AI 英雄对外塔开始一次普攻。'
              '这些数值不是命中数、伤害、死亡率或胜率，连续事件也可能来自同一场交战。', '',
              '[分线守塔前](pre-defense.csv) · [用药前复测](pre-tonics.csv) · [攻城改进前](pre-siege.csv) · [支援改进前](pre-rotation.csv) · [持续锁定前](pre-battery.csv) · [近战调整前](pre-footwork.csv) · [当前整局记录](defense.csv) · '
              '[采样方式](../client/tests/DefenseSurvey.zan) · [玩家指令](../client/tests/MatchScript.zan)', '']
    lines += ['### 塔锁定与拆塔起手', '',
              '最后一行按每 100 次 AI 拆塔起手折算对应的塔锁定次数，'
              '用于观察推进时承受防御塔普攻的相对变化。', '']
    def siege_rate(row):
        return '—' if row['siegeShots'] == 0 else f"{row['towerLocks'] / row['siegeShots'] * 100:.2f}"
    siege_rows = [
        ['塔锁定', *(str(row['towerLocks']) for row in totals[-5:])],
        ['前 210 秒塔锁定', *(str(row['earlyLocks']) for row in totals[-5:])],
        ['带标记锁定', *(str(row['markedLocks']) for row in totals[-5:])],
        ['AI 拆塔起手', *(str(row['siegeShots']) for row in totals[-5:])],
        ['每百次拆塔起手对应塔锁定', *(siege_rate(row) for row in totals[-5:])],
    ]
    table(['指标', '攻城改进前', '支援改进前', '持续锁定前', '近战调整前', '当前'], siege_rows)
    lines += ['## 原七人回归 · 团战换位与突进', '', '![七人单挑前后对比](../preview/balance.png)', '',
              '本节的上版采用启用团战换位之前的 AI。单挑图和下方标注“调整前”的历史对比仍采用最早的基准版本。三个场景组均用于调整或复测 AI，每组 336 场。', '',
              '- 常规组单挑距离 72、132、192，三人队起始距离 144，相邻队员间距 82。',
              '- 分散组单挑距离 100、165、230，三人队起始距离 184，队员间距 112。两组均按首发英雄序号依次加 2、对 7 取余选择队友。',
              '- 轮换组覆盖 2v2 至 5v5，起始距离 150，队员间距 64。队友序号依次加 3、对 7 取余。例如逐浪弓手首发时，队友依次为夜刃、翠羽灵使、潮汐法师和赤焰炮手。', '',
              '最大平均偏差取七名英雄或七套固定阵容各自平均值的最大绝对值。对位平均差距先将每对的换边结果取平均，再对 21 个对位的绝对值求平均。两项越小，整体生命交换越接近。', '']
    rows = []
    for layout, old, new in rounds:
        for size in sorted({r['size'] for r in new}):
            for gear, label in enumerate(('空装','满装')):
                peaks, pairs = [], []
                for data in (old, new):
                    peaks.append(max(abs(margin(data, i, size, gear)) for i in HEROES))
                    pairs.append(mean(abs(margin(data, i, size, gear, j)) for i in HEROES for j in range(i)))
                rows.append([f'{layout} {size}v{size} {label}', *[f'{v:.1f}' for v in peaks+pairs]])
    table(['场景','上版最大平均偏差','当前最大平均偏差','上版对位平均差距','当前对位平均差距'], rows)
    lines += ['### 各阵容剩余生命比例差 · 上版 → 当前', '',
              '各列为首发英雄。队友按对应组的规则确定。每个格子统计与其余六队换边交锋的 12 场结果，不能单独归因于首发英雄。', '']
    table(['场景', *NAMES],
          [[f'{layout} {n}v{n} {label}']+
           [f'{margin(old,i,n,g):+.1f} → {margin(new,i,n,g):+.1f}' for i in HEROES]
           for layout, old, new in rounds for n in sorted({r['size'] for r in new if r['size']>1})
           for g,label in enumerate(('空装','满装'))])
    lines += ['[上版常规组](pre-formation.csv) · [当前常规组](current.csv) · [上版分散组](pre-formation-spread.csv) · [当前分散组](spread.csv) · [上版轮换组](pre-formation-teams.csv) · [当前轮换组](teams.csv)', '']
    lines += ['## 七名英雄平均值的最大绝对偏差', '', '取各英雄先对所有对手求平均后的最大绝对值。具体克制关系见下表。', '']
    table(['条件','调整前','调整后'], [[label]+[f'{max(abs(margin(r,i,1,g)) for i in HEROES):.1f}' for r in (before,after)] for g,label in enumerate(('空装','满装'))])
    for gear, label in enumerate(('空装','满装')):
        lines += [f'## {label}单挑 · 逐对结果', '']
        table(['英雄',*NAMES,'平均'], [[NAMES[i]]+['—' if i==j else f'{margin(after,i,1,gear,j):+.1f}' for j in HEROES]+[f'{margin(after,i,1,gear):+.1f}'] for i in HEROES])
    lines += ['## 固定三人队 · 每队每档装备 12 场', '', '每行固定三人，首发同时决定队友与站位。数据只适用于该阵容，无法拆分个人贡献。','']
    table(['首发 / 队友 / 队友','空装调整前','空装调整后','满装调整前','满装调整后'],
          [[' / '.join(NAMES[(i+j*2)%7] for j in range(3))]+[f'{margin(r,i,3,g):+.1f}' for g in (0,1) for r in (before,after)] for i in HEROES])
    rules = (ROOT/'client/src/Rules.zan').read_text('utf-8')
    stats = {k:v.replace(' ','').split(',') for k,v in re.findall(r'(\w+)=new (?:int|double)\[\]\{([^}]+)',rules)}
    lines += ['## 当前战斗参数', '', '属性为一级空装。每升一级增加表内成长值，上限 10 级。普攻间隔和冷却均以秒计。', '']
    table(['英雄','生命','生命成长','攻击','攻击成长','普攻射程','普攻间隔','每秒移速','Q / W / E / R 冷却'],
          [[NAMES[i]]+[stats[key][i] for key in ('health','lifeGrowth','attack','attackGrowth','reach')]+[f"{int(stats['interval'][i])/50:g}",f"{float(stats['speed'][i])*50:g}",' / '.join(f'{int(t)/50:g}' for t in stats['cooldown'][4*i:4*i+4])] for i in HEROES])
    lines += ['### 远征队一级属性', '', '成长、射程、攻速、移速与四技能基础参数沿用对应职业。各自的专属效果见[英雄说明](../README.md#英雄和阵容)。', '']
    table(['英雄','基础职业','生命','攻击'],
          [[name, NAMES[i if i < 7 else 3], stats['expeditionLife'][i], stats['expeditionAttack'][i]] for i,name in enumerate(ALL_NAMES[7:])])
    lines += ['### 每段技能伤害', '', '基础值加上等级成长乘以已升等级数，再加技能强度乘以系数后向下取整，以及持有潮刃时的额外值。未计被动、中心命中、减伤及其他增益。海皇 Q 后两戟命中同一人各按 55% 结算。法师、炮手与灵使的 R 分三次判定。', '']
    table(['英雄','Q 基础','每级','技强系数','潮刃','R 基础','每级','技强系数','潮刃'],
          [[NAMES[i]]+[stats[slot+key][i]+('%' if key=='Magic' else '') for slot in ('q','r') for key in ('Base','Growth','Magic','Blade')] for i in HEROES])
    lines += ['[原七人基准](baseline.csv) · [原七人常规组](current.csv) · [场景定义](../client/tests/Balance.zan) · [战斗参数](../client/src/Rules.zan) · [返回说明](../README.md)', '', '短战 CSV 中 a、b 为文首十五人表从 0 开始的首发序号，gear 取 0 为空装、1 为满装，hpA 与 hpB 为各队成员剩余生命千分比之和。每秒 50 步。']
    overview(before, after)
    for source in (measured, spread, teams, survey, expedition, pace, expert, crown, breach, ROOT/'build/pace-extra.csv', ROOT/'build/pace-extra-expert.csv'):
        (REPORT/source.name).write_bytes(source.read_bytes())
    (REPORT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Verified skirmishes, defense, pace, push history, 36 crown pairs and 120 core finishes. Report:', REPORT/'README.md')


if __name__=='__main__':
    publish()
