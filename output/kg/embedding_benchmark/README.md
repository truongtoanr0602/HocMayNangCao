# Thử nghiệm embedding node KG

Phạm vi: chỉ KG + embedding node Điều/Khoản/Điểm (4534 node); không BM25, không embed chunk.
Quy trình đầy đủ (E0–E9) và các lệnh: `evaluation/README.md`.

## Phạm vi hiện tại

Bốn thư mục mô hình chính dùng cùng 99 câu DEV. Dữ liệu MiniLM cũ chỉ có 20 câu DEV đã được lưu riêng.
Thư mục `pool/` giữ kết quả dùng để duyệt. Các bảng dưới đây mô tả thí nghiệm trước khi có bước ánh xạ Text v2 sang Text v1.
Xem [kết quả P1 và P2 hiện tại](../../../BaoCao/P2_Ontology_KHop.md).

## Trạng thái (2026-12-01)

Bộ câu hỏi đã mở rộng lên **197 câu** (dev 99 / test 98) và toàn bộ 4359 dòng pooling mù đã được duyệt (nhãn **v2**,
123 node đúng được thêm). 4213 dòng là nháp Claude được người xác nhận, 146 dòng do người tự quyết; người duyệt quyết
khác nháp 3/4233 lần (`evaluation/summary.json`). Các run dev được gắn lại nhãn bằng `python -m legal_kg.relabel_runs`.

**Model chính: vn-embedding.** Cấu hình được chốt lại trên dev 99 câu (`evaluation/frozen_config.json`, 2026-12-01):
model M = **vn-embedding**, text Điều v1, pipeline P1, ngưỡng từ chối 0.470. `legal_kg.ask` lấy model và pipeline mặc
định từ file này. Lần chốt trước (2026-11-10, dev 20 câu) chọn e5-base. Trên test lần đó, vn-embedding đã tốt hơn e5-base
có ý nghĩa, và trên dev mới vn-embedding hơn cả ba model còn lại có ý nghĩa. Kết quả test lần 2 và lịch sử hai lần chốt:
[`REPORT.md`](REPORT.md). Trên test, vn-embedding đạt Recall@5 0.935, và 0.917 trên 78 câu test mới.

| Model | Hugging Face | Chiều | Token/cửa sổ | Encode trên T4 |
|---|---|---:|---:|---:|
| e5-small | `intfloat/multilingual-e5-small` | 384 | 512 | 19 s |
| e5-base | `intfloat/multilingual-e5-base` | 768 | 512 | 62 s |
| vn-embedding | `AITeamVN/Vietnamese_Embedding` | 1024 | 8192 | 215 s |
| bge-m3 | `BAAI/bge-m3` | 1024 | 8192 | 206 s |

Mọi model được encode trong **cùng một môi trường** (Colab, Tesla T4, float32, tắt TF32;
phiên bản thư viện trong `colab_env.txt`) để so sánh công bằng; revision model được pin trong từng `manifest.json`.
`bge-m3` chỉ có `pytorch_model.bin` trên nhánh chính nên được nạp qua `weights_only`; các model khác dùng safetensors.

## Kết quả dev (P1, text v1, nhãn v2, 99 câu, 85 có đáp án)

| Model | Recall nhóm @1 | @5 | Node chính @5 | MRR@10 |
|---|---:|---:|---:|---:|
| e5-small | 0.457 | 0.684 | 0.410 | 0.582 |
| e5-base | 0.502 | 0.725 | 0.555 | 0.638 |
| **vn-embedding** | **0.665** | **0.884** | 0.673 | **0.827** |
| bge-m3 | 0.573 | 0.767 | **0.708** | 0.747 |

- vn-embedding hơn bge-m3, e5-base và e5-small có ý nghĩa thống kê (CI 95% paired bootstrap của chênh lệch Recall@5:
  [+0.047, +0.194], [+0.088, +0.235], [+0.120, +0.284]).
- Text Điều v2 kém v1 ở cả 4 model (vn-embedding 0.884 → 0.810). P2, router+P2, k-hop và ontology không tăng Recall@5;
  các bảng `pipelines.md` và `text_versions.md` giữ số liệu cũ. Bảng `khop_onto_dev.md` đã chuyển vào bản lưu.
- Thứ hạng có thể đảo khi cosine của hai node chỉ chênh khoảng 0.001 (ví dụ khi nâng phiên bản thư viện).
- `minilm` (`paraphrase-multilingual-MiniLM-L12-v2`, cửa sổ 128 token) chỉ chạy trên CPU ngoài môi trường chung, cho
  40 câu đầu, nên không vào bảng so sánh; top-10 của nó chỉ được dùng để mở rộng pool duyệt.

## Neo4j

Vector cả 4 model đã nạp vào snapshot `1d10ded4…` (thuộc tính `embedding_<model>`, index cosine
`kg_node_embedding_<model>`). Vector của vn-embedding được nạp lại ngày 2026-12-01 từ run dev hiện tại. Độ khớp top-10
giữa vector index (HNSW, overfetch 10) và cosine chính xác của vn-embedding là **0.979** trên 99 câu dev (81/99 câu
khớp hoàn toàn). Các model khác mới được đo trên 20 câu dev cũ: e5-small 0.99, e5-base 0.965, bge-m3 0.945
(`<model>/ann_check.json`).

## File

| File | Nội dung |
|---|---|
| `comparison.md/.json` | So sánh 4 model (P1, text v1, nhãn v2), CI bootstrap, ngưỡng từ chối, thông tin encode |
| `pipelines.md/.json` | P1-budget / P2 / router+P2 cho từng model |
| `text_versions.md/.json` | Text Điều v1 và v2 |
| `<model>/` | `manifest.json`, `results.json`, `predictions.json` (top-20/câu), `query_ids.json`, `ann_check.json`; `node_vectors.npy`, `query_vectors.npy` (gitignore) |
| `<model>/p1-budget`, `p2` | Kết quả do `legal_kg.kg_expansion` tạo. Thí nghiệm router cũ chỉ còn trong báo cáo và bản lưu DEV, dữ liệu TEST giữ nguyên |
| `text-v2/<model>/` | Run với text Điều v2 |
| `test/`, `text-v2/test/` | Run test của lần chốt hiện tại và báo cáo `test/comparison.md`, `pipelines.md`, `text_versions.md`; `test_runs.json` đếm số lần chạy |
| `REPORT.md` | Báo cáo cuối (issue #11) |
| `pool/{dev,test}/<model>/pool.json` | Top-10 node ID theo thứ tự chữ cái, không điểm, để duyệt pooling mù |

Vector `.npy` được giữ trên máy. Gói Colab cũ nằm dưới `output/kg/archives/`. Tránh giải nén đè dữ liệu hiện tại vì nhãn và mã nguồn đã thay đổi.
