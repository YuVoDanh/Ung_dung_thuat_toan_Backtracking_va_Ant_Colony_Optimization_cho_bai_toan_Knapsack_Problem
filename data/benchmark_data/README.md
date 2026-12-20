# Bộ benchmark Knapsack 0/1

Thư mục có 10 ca, gồm hai loại dữ liệu tại mỗi quy mô 30, 50, 100, 200 và 500 món. Mỗi tệp `.kp` có số món ở dòng đầu, sức chứa ở dòng hai, sau đó là từng cặp giá trị và trọng lượng. Sức chứa được giữ theo nguồn.

## Nguồn

- **30 món** dùng hai ca KB002001 và KB002201 từ Aled Williams, *0/1 Knapsack Benchmark Dataset* (2026). Nguồn [Zenodo](https://doi.org/10.5281/zenodo.21976185), giấy phép CC BY 4.0. Hai ca được chuyển từ CSV sang KP và đổi định dạng tên món. Giá trị tối ưu tham chiếu lần lượt là 13903 và 7847.
- **50, 100, 200, 500 món** dùng các tệp `R01000/s000.kp` của [kplib](https://github.com/likr/kplib/tree/c5bea0df8169749caaba5ce7dfcf21437aa1ca5c), giấy phép CC BY 4.0. Hai nhóm gốc là `00Uncorrelated` và `02StronglyCorrelated`. Các tệp giữ nguyên nội dung.

kplib ghi nguồn phương pháp sinh trong Kellerer, Pferschy và Pisinger, *Exact solution of the knapsack problem*, 2004, trang 117–160.

`manifest.json` ghi nguồn, mã ca, liên kết, SHA-256 và nghiệm tham chiếu nếu có. Giá trị tham chiếu của Zenodo được kiểm tra khi Backtracking xác nhận tối ưu. Kplib đi kèm không có nghiệm tham chiếu trong danh mục này.

Hai nguồn có quy tắc sinh dữ liệu riêng. Khi phân tích kết quả, hãy ghi rõ nguồn của từng ca. Mỗi loại và quy mô hiện có một ca.
