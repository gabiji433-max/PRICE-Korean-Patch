# PRICE 한글 패치 설치 도구
# 사용자 PC에 설치된 정품 게임 파일(C.xp3)을 읽어 한글 패치(scenario.xp3)를 만든다.
# 게임 원본 파일은 수정하지 않으며, scenario.xp3를 지우면 원래대로 돌아간다.
import sys, os, re, json, struct, zlib, hashlib, subprocess

PATCH_NAME = 'scenario.xp3'
MARKER = 'price_kr_patch.txt'
FONT = '맑은 고딕'
VERSION = '1.0.0'


def resource(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    for p in (os.path.join(base, name), os.path.join(base, '..', 'data', name)):
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


# ---------- 게임 폴더 찾기 ----------
def steam_libraries():
    roots = []
    try:
        import winreg
        for hive, key in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam'),
                          (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam')):
            try:
                with winreg.OpenKey(hive, key) as k:
                    for name in ('SteamPath', 'InstallPath'):
                        try:
                            roots.append(winreg.QueryValueEx(k, name)[0])
                        except OSError:
                            pass
            except OSError:
                pass
    except ImportError:
        pass
    roots.append(r'C:\Program Files (x86)\Steam')
    libs = []
    for r in roots:
        r = os.path.normpath(r)
        if r not in libs:
            libs.append(r)
        vdf = os.path.join(r, 'steamapps', 'libraryfolders.vdf')
        if os.path.exists(vdf):
            for m in re.findall(r'"path"\s+"([^"]+)"', open(vdf, encoding='utf-8', errors='ignore').read()):
                p = os.path.normpath(m.replace('\\\\', '\\'))
                if p not in libs:
                    libs.append(p)
    return libs


def is_game_dir(d):
    return d and os.path.isfile(os.path.join(d, 'C.xp3')) and os.path.isfile(os.path.join(d, 'PRICE.exe'))


def find_game():
    if len(sys.argv) > 1 and is_game_dir(sys.argv[1]):
        return sys.argv[1]
    here = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))
    if is_game_dir(here):
        return here
    for lib in steam_libraries():
        d = os.path.join(lib, 'steamapps', 'common', 'PRICE')
        if is_game_dir(d):
            return d
    return None


def game_running():
    try:
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq PRICE.exe'], capture_output=True, text=True,
                             creationflags=0x08000000).stdout
        return 'PRICE.exe' in out
    except Exception:
        return False


# ---------- xp3 읽기/쓰기 (파일별 XOR: 키 = 0xFE - adler32 하위 바이트) ----------
def read_xp3(path):
    f = open(path, 'rb')
    f.seek(11); off = struct.unpack('<Q', f.read(8))[0]
    f.seek(off); flag = f.read(1)[0]
    if flag == 0x80:
        f.read(8); off = struct.unpack('<Q', f.read(8))[0]; f.seek(off); flag = f.read(1)[0]
    if flag & 1:
        clen, ulen = struct.unpack('<QQ', f.read(16)); idx = zlib.decompress(f.read(clen))
    else:
        ulen = struct.unpack('<Q', f.read(8))[0]; idx = f.read(ulen)
    files = {}; i = 0
    while i < len(idx):
        tag = idx[i:i+4]; size = struct.unpack('<Q', idx[i+4:i+12])[0]; body = idx[i+12:i+12+size]
        if tag == b'File':
            j = 0; segs = []; adl = 0; name = None
            while j < len(body):
                t = body[j:j+4]; s = struct.unpack('<Q', body[j+4:j+12])[0]; b = body[j+12:j+12+s]
                if t == b'info':
                    n = struct.unpack('<H', b[20:22])[0]; name = b[22:22+n*2].decode('utf-16le')
                elif t == b'segm':
                    for k in range(0, s, 28):
                        segs.append(struct.unpack('<IQQQ', b[k:k+28]))
                elif t == b'adlr':
                    adl = struct.unpack('<I', b[:4])[0]
                j += 12 + s
            if name.endswith(('.ks', '.tjs')):
                data = b''
                for fl, o, ol, pl in segs:
                    f.seek(o); r = f.read(pl); data += zlib.decompress(r) if fl & 7 else r
                key = (0xFE - (adl & 0xFF)) & 0xFF
                dec = bytes(x ^ key for x in data)
                files[name] = dec if zlib.adler32(dec) == adl else data
        i += 12 + size
    return files


def write_xp3(files, path):
    body = bytearray(b'XP3\r\n \n\x1a\x8b\x67\x01' + b'\0' * 8)
    index = bytearray()
    for name, plain in files.items():
        adl = zlib.adler32(plain) & 0xffffffff
        key = (0xFE - (adl & 0xFF)) & 0xFF
        comp = zlib.compress(bytes(x ^ key for x in plain), 9)
        off = len(body); body += comp
        info = struct.pack('<IQQH', 0, len(plain), len(comp), len(name)) + name.encode('utf-16le')
        segm = struct.pack('<IQQQ', 1, off, len(plain), len(comp))
        adlr = struct.pack('<I', adl)
        ent = b''.join(t + struct.pack('<Q', len(d)) + d for t, d in
                       ((b'info', info), (b'segm', segm), (b'adlr', adlr)))
        index += b'File' + struct.pack('<Q', len(ent)) + ent
    ioff = len(body)
    ci = zlib.compress(bytes(index), 9)
    body += b'\x01' + struct.pack('<QQ', len(ci), len(index)) + ci
    body[11:19] = struct.pack('<Q', ioff)
    tmp = path + '.tmp'
    open(tmp, 'wb').write(body)
    os.replace(tmp, path)


# ---------- 패치 만들기 ----------
class PatchError(Exception):
    pass


SAFE_WRAP = '''function Util_EngSentenceFormate(sentence, spaceLength)
{
	var result = [];
	var s = "" + sentence;
	while(s.length > spaceLength)
	{
		var cut = -1;
		for(var k = spaceLength; k > 0; k--) { if(s[k] == " ") { cut = k; break; } }
		if(cut > 0) { result.add(s.substring(0, cut)); s = s.substring(cut + 1); }
		else { result.add(s.substring(0, spaceLength)); s = s.substring(spaceLength); }
	}
	result.add(s);
	return result;
}'''


def build_patch(game_dir):
    data = json.load(open(resource('ko.json'), encoding='utf-8'))
    src = read_xp3(os.path.join(game_dir, 'C.xp3'))
    need = set(data['lines']) | set(data['tables']) | {'script.ks', 'clueScript.ks', 'itemScript.ks', 'saveload.ks', 'first.ks'}
    missing = need - set(src)
    if missing:
        raise PatchError('게임 파일에서 %s 를 찾지 못했습니다.' % ', '.join(sorted(missing)))
    text = lambda fn: out[fn] if fn in out else src[fn].decode('utf-16')
    out = {}

    # 대사: 줄 단위, 원문 줄의 확인값이 맞을 때만 교체
    bad = 0
    for fn, rows in data['lines'].items():
        lines = text(fn).split('\n')
        for i, h, new in rows:
            if i >= len(lines) or hashlib.sha1(lines[i].encode('utf-8')).hexdigest()[:10] != h:
                bad += 1; continue
            lines[i] = new
        out[fn] = '\n'.join(lines)
    if bad:
        raise PatchError('게임 버전이 패치와 다릅니다(맞지 않는 줄 %d개). 스팀 영문판 v1.3.5용 패치입니다.' % bad)

    # 단서/아이템 이름과 설명
    for fn, table in data['tables'].items():
        def rep(m):
            blk = m.group(0)
            ident = re.search(r'"identity"=>(\d+)', blk).group(1)
            if ident not in table:
                return blk
            t, d = table[ident]
            blk = re.sub(r'"title"=>"[^"]*"', lambda _: '"title"=>"%s"' % t, blk, count=1)
            return re.sub(r'"description"=>"[^"]*"', lambda _: '"description"=>"%s"' % d, blk, count=1)
        out[fn] = re.sub(r'%\[.*?\]', rep, text(fn), flags=re.S)

    def sub(fn, old, new, count=1):
        t = text(fn)
        if old not in t:
            raise PatchError('%s 에서 바꿀 부분을 찾지 못했습니다.' % fn)
        out[fn] = t.replace(old, new) if count == 0 else t.replace(old, new, count)

    # 한글 폭에 맞춘 줄바꿈 글자 수
    sub('clueScript.ks', 'Util_EngSentenceFormate(text, 70)', 'Util_EngSentenceFormate(text, 34)')
    sub('itemScript.ks', 'Util_EngSentenceFormate(f.item_data[it].title,13)', 'Util_EngSentenceFormate(f.item_data[it].title,7)')
    sub('itemScript.ks', 'Util_EngSentenceFormate(text, 20)', 'Util_EngSentenceFormate(text, 10)')
    sub('saveload.ks', ',20)[0]', ',10)[0]', 0)

    # 글꼴: 맑은 고딕 굵게 (보통 굵기는 엔진에서 얇은 세로획이 지워짐)
    for fn in ('clueScript.ks', 'itemScript.ks', 'saveload.ks'):
        out[fn] = text(fn).replace('黑体', FONT).replace('幼圆', FONT)
    for fn in ('clueScript.ks', 'itemScript.ks'):
        out[fn] = re.sub(r'(\t*)(\w+)\.face="%s";' % FONT,
                         lambda m: '%s%s.face="%s";\n%s%s.bold=true;' % (m.group(1), m.group(2), FONT, m.group(1), m.group(2)),
                         out[fn])
    sub('first.ks', '[jump storage=loading.ks target=*loading]',
        '[eval exp="kag.chDefaultFace=\'%s\'; kag.setMessageLayerUserFont();'
        ' for(var i=0;i<kag.fore.messages.count;i++){kag.fore.messages[i].defaultBold=true;kag.back.messages[i].defaultBold=true;kag.fore.messages[i].resetFont();kag.back.messages[i].resetFont();}"]\r\n'
        '[jump storage=loading.ks target=*loading]' % FONT)

    # 줄바꿈 함수: 공백이 없으면 범위를 벗어나 멈추던 원작 버그 수정
    t2, n = re.subn(r'function Util_EngSentenceFormate\(.*?\n\treturn result;\s*\n\}', lambda _: SAFE_WRAP,
                    text('script.ks'), flags=re.S)
    if n != 1:
        raise PatchError('script.ks 에서 줄바꿈 함수를 찾지 못했습니다.')
    out['script.ks'] = t2

    # 단서/아이템 데이터를 세이브가 아닌 전역 변수에 둠 (예전 영어 세이브를 불러도 한글 유지)
    for fn, var in (('itemScript.ks', 'item_data'), ('clueScript.ks', 'clue_data')):
        out[fn] = text(fn).replace('f.' + var, 'global.kr_' + var)

    # 원작 진행 버그: 오르골에 톱니바퀴를 먼저 끼우면 작은 열쇠를 얻을 수 없던 문제
    sub('searchScript.ks', '[if exp="item_obj.isItem(9)!=-1 & item_obj.isItem(3)!=-1"]',
        '[if exp="item_obj.isItem(9)!=-1 && (item_obj.isItem(3)!=-1 || f.mbFlag==1) && item_obj.isItem(10)==-1 && f.fuhuoFlag!=1"]')

    files = {fn: b'\xff\xfe' + t.encode('utf-16le') for fn, t in out.items()}
    files[MARKER] = ('PRICE 한글 패치 %s\r\n' % VERSION).encode('utf-8')
    return files


def xp3_names(path):
    f = open(path, 'rb')
    if f.read(11) != b'XP3\r\n \n\x1a\x8b\x67\x01':
        return []
    off = struct.unpack('<Q', f.read(8))[0]
    f.seek(off); flag = f.read(1)[0]
    if flag == 0x80:
        f.read(8); off = struct.unpack('<Q', f.read(8))[0]; f.seek(off); flag = f.read(1)[0]
    if flag & 1:
        clen, ulen = struct.unpack('<QQ', f.read(16)); idx = zlib.decompress(f.read(clen))
    else:
        idx = f.read(struct.unpack('<Q', f.read(8))[0])
    return _names_from_index(idx)


def _names_from_index(idx):
    names = []; i = 0
    while i < len(idx):
        tag = idx[i:i+4]; size = struct.unpack('<Q', idx[i+4:i+12])[0]; body = idx[i+12:i+12+size]
        if tag == b'File':
            j = 0
            while j < len(body):
                t = body[j:j+4]; s = struct.unpack('<Q', body[j+4:j+12])[0]; b = body[j+12:j+12+s]
                if t == b'info':
                    n = struct.unpack('<H', b[20:22])[0]; names.append(b[22:22+n*2].decode('utf-16le'))
                j += 12 + s
        i += 12 + size
    return names


def is_our_patch(path):
    try:
        return MARKER in xp3_names(path)
    except Exception:
        return False


def install(game_dir):
    target = os.path.join(game_dir, PATCH_NAME)
    files = build_patch(game_dir)
    if os.path.exists(target) and not is_our_patch(target):
        bak = target + '.bak'
        os.replace(target, bak)
        print('  기존 %s 파일을 %s 로 백업했습니다.' % (PATCH_NAME, os.path.basename(bak)))
    write_xp3(files, target)
    print('  설치 완료: %s' % target)


def uninstall(game_dir):
    target = os.path.join(game_dir, PATCH_NAME)
    bak = target + '.bak'
    if os.path.exists(target) and is_our_patch(target):
        os.remove(target)
        print('  한글 패치를 제거했습니다.')
        if os.path.exists(bak):
            os.replace(bak, target)
            print('  백업해 둔 원래 %s 를 되돌렸습니다.' % PATCH_NAME)
    else:
        print('  설치된 한글 패치가 없습니다.')


def main():
    print('=' * 50)
    print('  PRICE 한글 패치 v%s' % VERSION)
    print('=' * 50)
    game = find_game()
    while not game:
        print('\n게임 폴더를 찾지 못했습니다.')
        print('PRICE.exe 가 있는 폴더 경로를 붙여 넣고 Enter (그냥 Enter 는 종료):')
        p = input('> ').strip().strip('"')
        if not p:
            return
        game = p if is_game_dir(p) else None
    print('\n게임 폴더: %s' % game)
    if game_running():
        print('\n게임이 실행 중입니다. 게임을 완전히 끈 뒤 다시 실행해 주세요.')
        return
    installed = is_our_patch(os.path.join(game, PATCH_NAME))
    print('현재 상태: %s\n' % ('한글 패치 설치됨' if installed else '설치 안 됨'))
    print('  1. 한글 패치 설치%s' % (' (다시 설치)' if installed else ''))
    print('  2. 한글 패치 제거')
    print('  그 밖의 키: 종료')
    c = input('\n선택> ').strip()
    try:
        if c == '1':
            install(game)
            print('\n※ 패치 전에 만든 세이브는 오류가 날 수 있으니 새로 시작하는 것을 권장합니다.')
        elif c == '2':
            uninstall(game)
    except PatchError as e:
        print('\n[실패] %s' % e)
    except PermissionError:
        print('\n[실패] 게임 폴더에 쓸 권한이 없습니다. 이 프로그램을 관리자 권한으로 실행해 보세요.')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('\n[오류] %s: %s' % (type(e).__name__, e))
    if getattr(sys, 'frozen', False) or os.name == 'nt':
        input('\nEnter 를 누르면 창이 닫힙니다.')
