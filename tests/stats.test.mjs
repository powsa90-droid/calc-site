// node --test tests/   (방문 통계: 유입 분류·기록·집계)
import { test } from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { classify, cleanTag } from "../lib/common.js";
import { onRequestPost as hit } from "../functions/api/hit.js";
import { onRequestGet as stats } from "../functions/api/stats.js";
import { makeToken, COOKIE } from "../lib/common.js";

const SELF = "howmuchnote.com";

// ---- 유입 분류
test("네이버 블로그 글에서 온 방문은 '네이버 블로그'로 분류하고 글 주소를 남긴다", () => {
  const r = classify("https://m.blog.naver.com/dungi/223456789?trackingCode=x", SELF);
  assert.equal(r.name, "네이버 블로그");
  assert.equal(r.group, "SNS");
  assert.equal(r.url, "blog.naver.com/dungi/223456789");
});
test("옛 주소 형식의 네이버 블로그는 글 번호 매개변수만 남긴다", () => {
  const r = classify("https://blog.naver.com/PostView.naver?blogId=dungi&logNo=22345&from=search", SELF);
  assert.equal(r.url, "blog.naver.com/PostView.naver?blogId=dungi&logNo=22345");
});
test("네이버 카페에서 온 방문은 '네이버 카페'로 분류한다", () => {
  const r = classify("https://cafe.naver.com/imsanbu/1234567", SELF);
  assert.equal(r.name, "네이버 카페");
  assert.equal(r.url, "cafe.naver.com/imsanbu/1234567");
});
test("출처가 사이트 첫 주소뿐이면 글 주소는 비운다", () => {
  assert.equal(classify("https://blog.naver.com/", SELF).url, "");
});
test("그 밖의 사이트는 기타 유입이고 주소를 남기되 물음표 뒤는 버린다", () => {
  const r = classify("https://www.clien.net/service/board/park/123?po=0&token=abc", SELF);
  assert.equal(r.name, "기타 유입");
  assert.equal(r.url, "clien.net/service/board/park/123");
});
test("네이버 검색은 검색어를 남기고 주소는 남기지 않는다", () => {
  const r = classify("https://search.naver.com/search.naver?query=%EC%9D%B4%EC%82%AC+%EB%B9%84%EC%9A%A9", SELF);
  assert.equal(r.name, "네이버 검색");
  assert.equal(r.keyword, "이사 비용");
  assert.equal(r.url, "");
});
test("구글 검색은 검색어 없이 분류만 된다", () => {
  const r = classify("https://www.google.com/", SELF);
  assert.equal(r.name, "구글 검색");
  assert.equal(r.keyword, "");
});

// ---- 꼬리표
test("꼬리표는 소문자·숫자·점·줄표만 남기고 40자로 자른다", () => {
  assert.equal(cleanTag("NBlog.2026-12-11"), "nblog.2026-12-11");
  assert.equal(cleanTag("<script>"), "script");
  assert.equal(cleanTag("a".repeat(60)).length, 40);
  assert.equal(cleanTag(undefined), "");
});
test("출처가 비어 있어도 꼬리표 nblog가 있으면 네이버 블로그로 분류한다", () => {
  const r = classify("", SELF, "nblog");
  assert.equal(r.name, "네이버 블로그");
  assert.equal(r.tag, "nblog");
});
test("꼬리표 점 뒤의 세부 이름은 분류에 영향을 주지 않고 그대로 남는다", () => {
  const r = classify("", SELF, "kakao.family");
  assert.equal(r.name, "카카오톡");
  assert.equal(r.tag, "kakao.family");
});
test("모르는 꼬리표는 '꼬리표 링크'로 분류한다", () => {
  const r = classify("", SELF, "newsletter");
  assert.equal(r.name, "꼬리표 링크");
  assert.equal(r.group, "기타");
});
test("꼬리표가 없고 출처도 없으면 직접 유입이다", () => {
  const r = classify("", SELF, "");
  assert.equal(r.name, "직접 유입");
  assert.equal(r.tag, "");
});
test("사이트 안에서 이동한 방문은 꼬리표가 있어도 사이트 내 이동이다", () => {
  const r = classify("https://howmuchnote.com/moving-cost/", SELF, "nblog");
  assert.equal(r.name, "사이트 내 이동");
  assert.equal(r.tag, "");
});
test("검색으로 들어온 방문은 꼬리표보다 검색 분류를 따른다", () => {
  const r = classify("https://www.google.com/", SELF, "nblog");
  assert.equal(r.name, "구글 검색");
});

// ---- 기록·집계 (D1 대신 메모리 SQLite)
function fakeD1() {
  const sq = new DatabaseSync(":memory:");
  const stmt = (sql, args = []) => ({
    bind: (...a) => stmt(sql, a),
    run: async () => { sq.prepare(sql).run(...args); return { success: true }; },
    all: async () => ({ results: sq.prepare(sql).all(...args) }),
    _exec: () => /^\s*select/i.test(sql) ? { results: sq.prepare(sql).all(...args) } : (sq.prepare(sql).run(...args), { results: [] }),
  });
  return { prepare: sql => stmt(sql), batch: async list => list.map(s => s._exec()), exec: async sql => sq.exec(sql), _sq: sq };
}
const env = () => ({ DB: fakeD1(), ADMIN_PASSWORD: "pw" });
const post = (body, ua = "Mozilla/5.0 (iPhone) Mobile", ip = "1.1.1.1") => new Request("https://howmuchnote.com/api/hit", {
  method: "POST", body: JSON.stringify(body), headers: { "User-Agent": ua, "CF-Connecting-IP": ip } });
async function getStats(e, qs = "") {
  const tok = await makeToken("pw");
  const res = await stats({ env: e, request: new Request("https://howmuchnote.com/api/stats" + qs, { headers: { Cookie: `${COOKIE}=${tok}` } }) });
  return res.json();
}

test("방문 기록에 출처 주소와 꼬리표가 저장된다", async () => {
  const e = env();
  await hit({ env: e, request: post({ p: "/moving-cost/", r: "https://blog.naver.com/dungi/111", t: "" }) });
  await hit({ env: e, request: post({ p: "/moving-cost/", r: "", t: "nblog.1211" }) });
  const rows = e.DB._sq.prepare("SELECT ref_name, ref_url, tag FROM hits ORDER BY id").all();
  assert.deepEqual(rows.map(r => ({ ...r })), [
    { ref_name: "네이버 블로그", ref_url: "blog.naver.com/dungi/111", tag: null },
    { ref_name: "네이버 블로그", ref_url: null, tag: "nblog.1211" },
  ]);
});
test("예전 구조의 표에도 새 칸이 추가되어 기록이 이어진다", async () => {
  const e = env();
  e.DB._sq.exec(`CREATE TABLE hits (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, day TEXT NOT NULL, path TEXT NOT NULL,
    ref_group TEXT NOT NULL, ref_name TEXT NOT NULL, ref_host TEXT, keyword TEXT, device TEXT NOT NULL, country TEXT, vid TEXT NOT NULL)`);
  e.DB._sq.exec("INSERT INTO hits (ts,day,path,ref_group,ref_name,device,vid) VALUES (1,'2026-12-01','/a/','기타','직접 유입','PC','v')");
  await hit({ env: e, request: post({ p: "/b/", r: "", t: "kakao" }) });
  const rows = e.DB._sq.prepare("SELECT path, tag FROM hits ORDER BY id").all();
  assert.deepEqual(rows.map(r => ({ ...r })), [{ path: "/a/", tag: null }, { path: "/b/", tag: "kakao" }]);
});
test("통계는 유입 경로별 도착 글과 기기, 출처 주소, 꼬리표를 돌려준다", async () => {
  const e = env();
  await hit({ env: e, request: post({ p: "/a/", r: "https://www.google.com/" }) });
  await hit({ env: e, request: post({ p: "/a/", r: "https://www.google.com/" }, "Mozilla/5.0 (Windows NT 10.0)", "2.2.2.2") });
  await hit({ env: e, request: post({ p: "/b/", r: "" }) });
  await hit({ env: e, request: post({ p: "/b/", r: "https://cafe.naver.com/imsanbu/77" }) });
  await hit({ env: e, request: post({ p: "/a/", r: "", t: "nblog.1211" }) });
  const d = await getStats(e);
  const pick = (list, n) => list.filter(x => x.n === n).map(({ n, ...rest }) => rest);
  assert.deepEqual(pick(d.refPages, "구글 검색"), [{ p: "/a/", c: 2 }]);
  assert.deepEqual(pick(d.refPages, "직접 유입"), [{ p: "/b/", c: 1 }]);
  assert.deepEqual(pick(d.refDevices, "구글 검색").sort((x, y) => x.d.localeCompare(y.d)), [{ d: "PC", c: 1 }, { d: "모바일", c: 1 }]);
  assert.deepEqual(d.refUrls, [{ n: "네이버 카페", u: "cafe.naver.com/imsanbu/77", c: 1 }]);
  assert.deepEqual(d.tags, [{ t: "nblog.1211", n: "네이버 블로그", c: 1 }]);
});
test("검색어마다 어느 글로 들어왔는지 함께 돌려준다", async () => {
  const e = env();
  const ref = "https://search.naver.com/search.naver?query=" + encodeURIComponent("이사 비용");
  await hit({ env: e, request: post({ p: "/a/", r: ref }) });
  await hit({ env: e, request: post({ p: "/a/", r: ref }, undefined, "3.3.3.3") });
  await hit({ env: e, request: post({ p: "/b/", r: ref }) });
  const d = await getStats(e);
  assert.deepEqual(d.keywordPages, [{ k: "이사 비용", p: "/a/", c: 2 }, { k: "이사 비용", p: "/b/", c: 1 }]);
});
