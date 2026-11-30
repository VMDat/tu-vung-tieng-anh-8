// Kiểm thử hàm gộp tiến độ (node tests/merge_test.mjs)
import fs from "node:fs";
const src = fs.readFileSync(new URL("../shared/merge.js", import.meta.url), "utf8");
const { mergeP, canon } = new Function(src + ";return {mergeP,canon}")();
let pass = 0, fail = 0;
const ok = (n, c, i) => { if (c) pass++; else { fail++; console.log("FAIL", n, i === undefined ? "" : JSON.stringify(i)); } };
const P = (t, o = {}) => ({ v: 3, t, M: {}, sp: {}, ts: {}, days: [], tests: [], mt: {}, ...o });

// 1. hai máy học từ khác nhau → có đủ cả hai
let a = P(100, { M: { x: 2, y: 1 }, ts: { "M:x": 90, "M:y": 95 } }), b = P(200, { M: { z: 2 }, ts: { "M:z": 150 } });
let m = mergeP(a, b);
ok("1 gộp từ của cả hai máy", m.M.x === 2 && m.M.y === 1 && m.M.z === 2, m.M);
// 2. cùng một từ: lấy thay đổi mới hơn, kể cả khi mới hơn là "chưa nhớ"
a = P(300, { M: { x: 2 }, ts: { "M:x": 100 } }); b = P(200, { M: { x: 0 }, ts: { "M:x": 180 } });
ok("2 cùng từ: lấy thay đổi mới nhất (0 sau 2)", mergeP(a, b).M.x === 0 && mergeP(b, a).M.x === 0);
// 3. gộp có tính đối xứng (đổi thứ tự cho kết quả dữ liệu như nhau)
a = P(100, { M: { x: 1, y: 2 }, sp: { x: 70 }, ts: { "M:x": 50, "M:y": 60, "S:x": 55 }, days: ["2026-11-01"] });
b = P(120, { M: { y: 0, z: 1 }, sp: { x: 90, z: 40 }, ts: { "M:y": 110, "M:z": 115, "S:x": 100, "S:z": 116 }, days: ["2026-11-02"] });
const d = o => canon({ M: o.M, sp: o.sp, days: o.days });
ok("3 đối xứng", d(mergeP(a, b)) === d(mergeP(b, a)), [mergeP(a, b).M, mergeP(b, a).M]);
// 4. điểm nói lấy cao nhất
ok("4 điểm nói cao nhất", mergeP(a, b).sp.x === 90 && mergeP(a, b).sp.z === 40);
// 5. ngày học cộng dồn, không trùng
ok("5 ngày học hợp lại", canon(mergeP(a, b).days) === canon(["2026-11-01", "2026-11-02"]));
// 6. xoá tiến độ (rz) không bị dữ liệu cũ của máy kia hồi sinh
a = P(500, { rz: 400, rzd: "2026-11-20", M: { n: 1 }, ts: { "M:n": 450 } });
b = P(300, { M: { x: 2, y: 2 }, sp: { x: 95 }, ts: { "M:x": 200, "M:y": 250, "S:x": 260 }, days: ["2026-11-10"] });
m = mergeP(a, b);
ok("6 sau khi xoá: từ cũ không hồi sinh", canon(m.M) === canon({ n: 1 }) && canon(m.sp) === "{}" && m.days.length === 0, m);
// 7. máy kia học thêm SAU lần xoá (offline) → giữ phần học sau xoá, bỏ phần trước
b = P(600, { M: { x: 2, y: 1 }, ts: { "M:x": 200, "M:y": 550 }, days: ["2026-11-10", "2026-11-21"] });
m = mergeP(a, b);
ok("7 giữ phần học sau lần xoá, bỏ phần trước", m.M.y === 1 && !("x" in m.M) && m.M.n === 1 && canon(m.days) === canon(["2026-11-21"]), m);
// 8. dữ liệu cũ không có dấu thời gian từng từ → dùng thời gian bản lưu
a = P(100, { M: { x: 2 } }); delete a.ts; b = P(200, { M: { x: 0 } }); delete b.ts;
ok("8 dữ liệu cũ (không ts): bản mới hơn thắng", mergeP(a, b).M.x === 0);
// 9. cài đặt (unit, tab) theo bản mới hơn
a = P(100, { unit: 3, tab: "flash" }); b = P(200, { unit: 7, tab: "speak" });
ok("9 cài đặt theo bản mới hơn", mergeP(a, b).unit === 7 && mergeP(b, a).unit === 7);
// 10. lịch sử kiểm tra: gộp, bỏ trùng, tối đa 20, mới trước
const T = (d, sc) => ({ d, sc, c: 1, n: 1, s: "U1" });
a = P(100, { tests: [T("2026-11-03", 80), T("2026-11-01", 50)] }); b = P(200, { tests: [T("2026-11-02", 60), T("2026-11-01", 50)] });
m = mergeP(a, b);
ok("10 lịch sử kiểm tra gộp đúng", m.tests.length === 3 && m.tests[0].d === "2026-11-03" && m.tests[2].d === "2026-11-01", m.tests);
a = P(100, { tests: Array.from({ length: 15 }, (_, i) => T("2026-10-" + String(i + 1).padStart(2, "0"), i)) });
b = P(200, { tests: Array.from({ length: 15 }, (_, i) => T("2026-09-" + String(i + 1).padStart(2, "0"), i)) });
ok("10b tối đa 20 bài", mergeP(a, b).tests.length === 20);
// 11. thời gian ghép thẻ: lấy nhanh nhất
a = P(100, { mt: { k: 30000 } }); b = P(200, { mt: { k: 25000, j: 40000 } });
ok("11 ghép thẻ: giữ thời gian nhanh nhất", mergeP(a, b).mt.k === 25000 && mergeP(a, b).mt.j === 40000);
// 12. dữ liệu rác không làm sập
let crash = false;
try { mergeP(P(1, { M: null, sp: "x", ts: [], days: "x", tests: [null, 1], mt: 5 }), P(2, { M: [], sp: null })); mergeP(null, P(1)); mergeP(P(1), null); mergeP("x", 5); } catch (e) { crash = e.message; }
ok("12 dữ liệu rác không làm sập", !crash, crash);
// 13. gộp lặp lại không đổi kết quả (idempotent)
a = P(100, { M: { x: 1 }, ts: { "M:x": 90 } }); b = P(200, { M: { y: 2 }, ts: { "M:y": 150 } });
m = mergeP(a, b);
ok("13 gộp lại lần nữa không đổi", canon(mergeP(m, b)) === canon(m) && canon(mergeP(m, m)) === canon(m));
// 14. lịch ôn (thẻ FSRS): lấy bản ôn gần nhất; bỏ thẻ cũ hơn lần xoá tiến độ
a = P(100, { C: { x: [2, -1, 3, 5, 50, 900, 1, 0], y: [2, -1, 8, 5, 60, 990, 2, 0] } });
b = P(200, { C: { x: [2, -1, 9, 4, 70, 990, 2, 0], z: [2, -1, 3, 5, 80, 900, 1, 0] } });
m = mergeP(a, b);
ok("14 lịch ôn: mỗi từ lấy bản ôn gần nhất, giữ từ chỉ có ở 1 máy", m.C.x[4] === 70 && m.C.y[4] === 60 && m.C.z[4] === 80, m.C);
ok("14b lịch ôn: gộp đối xứng", canon(mergeP(a, b).C) === canon(mergeP(b, a).C));
a = P(500, { rz: 75, C: { x: [2, -1, 3, 5, 70, 990, 2, 0], w: [2, -1, 3, 5, 90, 990, 1, 0] } });
ok("14c xoá tiến độ: bỏ lịch ôn cũ hơn lần xoá", canon(Object.keys(mergeP(a, b).C).sort()) === canon(["w", "z"]), mergeP(a, b).C);
ok("14d lịch ôn hỏng bị bỏ qua", canon(mergeP(P(1, { C: { q: "x", r: [1, 2] } }), P(2, { C: null })).C) === "{}");
console.log(`${pass}/${pass + fail} đạt`);
process.exit(fail ? 1 : 0);
