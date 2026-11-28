// Nội dung các trang chính sách / pháp lý. Số liệu (phí ship, hạn đổi trả, hạn giữ hàng) và thông tin pháp nhân
// đọc từ biến môi trường của dịch vụ giaodien để văn bản luôn khớp cấu hình thật (xem .env).
// Dòng bắt đầu bằng "- " được hiển thị thành danh sách.
// LƯU Ý: đây là bản dựng sẵn theo cách hệ thống đang vận hành, KHÔNG phải tư vấn pháp lý. Chủ cửa hàng phải điền
// thông tin pháp nhân thật (PHAP_NHAN_*) và nhờ người có chuyên môn rà soát trước khi mở bán.

export type Muc = { tieuDe: string; noiDung: string[] };
export type TrangPhapLy = { tieuDe: string; moTa: string; muc: Muc[] };

export type CauHinhPhapLy = {
  tenCuaHang: string; webUrl: string;
  tenPhapNhan: string; maSoThue: string; giayPhep: string; nguoiDaiDien: string;
  diaChi: string; dienThoai: string; email: string; gioLamViec: string;
  phiShip: number; mienPhiTu: number; hanThanhToanPhut: number; soNgayDoiTra: number;
};

const CHUA = 'Đang cập nhật';
const vnd = (n: number) => n.toLocaleString('vi-VN') + 'đ';
const co = (v: string) => v || CHUA;

export const NGAY_CAP_NHAT = '29/11/2026';

export function layCauHinhPhapLy(env: Record<string, string | undefined>, tenCuaHang: string): CauHinhPhapLy {
  const e = (k: string) => (env[k] || '').trim();
  const so = (k: string, macDinh: number) => { const n = Number(e(k)); return Number.isFinite(n) && e(k) !== '' ? n : macDinh; };
  return {
    tenCuaHang, webUrl: e('WEB_URL'),
    tenPhapNhan: e('PHAP_NHAN_TEN'), maSoThue: e('PHAP_NHAN_MST'), giayPhep: e('PHAP_NHAN_GIAY_PHEP'), nguoiDaiDien: e('PHAP_NHAN_NGUOI_DAI_DIEN'),
    diaChi: e('LIEN_HE_DIA_CHI'), dienThoai: e('LIEN_HE_DIEN_THOAI'), email: e('LIEN_HE_EMAIL'), gioLamViec: e('LIEN_HE_GIO_LAM_VIEC'),
    phiShip: so('PHI_VAN_CHUYEN', 30000), mienPhiTu: so('MIEN_PHI_VAN_CHUYEN_TU', 500000),
    hanThanhToanPhut: so('HAN_THANH_TOAN_PHUT', 15), soNgayDoiTra: so('SO_NGAY_DOI_TRA', 7),
  };
}

function lienHe(c: CauHinhPhapLy): string[] {
  return [
    `- Đơn vị: ${co(c.tenPhapNhan || c.tenCuaHang)}`,
    `- Địa chỉ: ${co(c.diaChi)}`,
    `- Điện thoại: ${co(c.dienThoai)}`,
    `- Email: ${co(c.email)}`,
    `- Giờ làm việc: ${co(c.gioLamViec)}`,
  ];
}

export function noiDungPhapLy(slug: string, c: CauHinhPhapLy): TrangPhapLy | null {
  const ten = c.tenCuaHang;
  const trang: Record<string, TrangPhapLy> = {
    'doi-tra': {
      tieuDe: 'Chính sách đổi trả và hoàn tiền',
      moTa: `Áp dụng cho đơn hàng mua tại ${ten}. Quy định này không loại trừ các quyền của người tiêu dùng theo pháp luật về bảo vệ quyền lợi người tiêu dùng.`,
      muc: [
        { tieuDe: '1. Thời hạn', noiDung: [
          `Bạn có thể gửi yêu cầu đổi hoặc trả hàng trong vòng ${c.soNgayDoiTra} ngày kể từ lúc đơn được ghi nhận là giao thành công.`,
          'Yêu cầu được gửi trong mục "Đơn hàng của tôi" (cần đăng nhập). Sau thời hạn trên, hệ thống không nhận yêu cầu mới; trường hợp sản phẩm lỗi, vui lòng liên hệ trực tiếp để được xem xét theo quy định pháp luật.',
        ] },
        { tieuDe: '2. Trường hợp được đổi, trả', noiDung: [
          '- Sản phẩm bị lỗi do nhà sản xuất (đường may, khóa kéo, rách, phai màu bất thường...).',
          '- Cửa hàng giao sai mẫu, sai màu, sai size hoặc thiếu hàng so với đơn.',
          '- Sản phẩm bị hư hại trong quá trình vận chuyển.',
          '- Bạn muốn đổi sang size hoặc màu khác của cùng sản phẩm, với điều kiện còn hàng.',
        ] },
        { tieuDe: '3. Điều kiện sản phẩm', noiDung: [
          '- Còn nguyên tem mác, chưa qua giặt, chưa qua sử dụng, không có mùi lạ, còn đầy đủ phụ kiện và quà tặng kèm (nếu có).',
          '- Không áp dụng đổi/trả với sản phẩm đã bị cắt sửa, dính bẩn do người dùng, hoặc hư hỏng do sử dụng sai cách.',
          'Cửa hàng có thể yêu cầu bạn cung cấp hình ảnh hoặc video thể hiện tình trạng sản phẩm để xử lý nhanh hơn.',
        ] },
        { tieuDe: '4. Quy trình', noiDung: [
          '- Bước 1: Gửi yêu cầu tại "Đơn hàng của tôi", chọn sản phẩm, lý do và (nếu đổi) size/màu mong muốn.',
          '- Bước 2: Cửa hàng xem xét và phản hồi qua email và thông báo trên website.',
          '- Bước 3: Nếu được chấp nhận, bạn gửi hàng về theo hướng dẫn. Cửa hàng kiểm tra hàng nhận lại.',
          '- Bước 4: Cửa hàng gửi sản phẩm đổi hoặc hoàn tiền.',
        ] },
        { tieuDe: '5. Chi phí vận chuyển đổi/trả', noiDung: [
          'Cửa hàng chịu phí vận chuyển nếu lỗi thuộc về cửa hàng hoặc sản phẩm lỗi. Với đổi/trả vì nhu cầu cá nhân của khách (đổi size, đổi ý), khách chịu phí vận chuyển hai chiều trừ khi cửa hàng có thông báo khác trong chương trình áp dụng.',
        ] },
        { tieuDe: '6. Hoàn tiền', noiDung: [
          'Sau khi nhận và kiểm tra hàng trả, cửa hàng hoàn tiền cho bạn bằng chuyển khoản ngân hàng. Việc hoàn tiền do nhân viên cửa hàng thực hiện thủ công nên cần thời gian xử lý; thời gian tiền về tài khoản còn phụ thuộc ngân hàng.',
          'Đơn đã thanh toán trước nhưng bị hủy (do hết hạn giữ hàng, hết hàng hoặc bạn hủy), hoặc bạn chuyển khoản trùng/sai số tiền, sẽ được đối chiếu và hoàn lại số tiền đã nhận. Vui lòng liên hệ cửa hàng kèm mã đơn và ảnh chụp giao dịch nếu chưa thấy hoàn tiền.',
          'Mã giảm giá đã dùng cho đơn bị hủy sẽ được hoàn lại lượt sử dụng nếu mã còn hiệu lực.',
        ] },
        { tieuDe: '7. Hủy đơn', noiDung: [
          'Bạn có thể tự hủy đơn khi đơn đang ở trạng thái "Chờ thanh toán" hoặc "Chờ xác nhận". Khi đơn đã được xác nhận hoặc đang giao, vui lòng liên hệ cửa hàng để được hỗ trợ.',
        ] },
        { tieuDe: '8. Liên hệ', noiDung: lienHe(c) },
      ],
    },
    'van-chuyen': {
      tieuDe: 'Chính sách vận chuyển và giao nhận',
      moTa: `Áp dụng cho đơn hàng đặt tại ${ten}.`,
      muc: [
        { tieuDe: '1. Phạm vi giao hàng', noiDung: ['Giao hàng toàn quốc thông qua các đơn vị vận chuyển đối tác. Địa chỉ giao hàng gồm số nhà/đường, phường/xã và tỉnh/thành phố; bạn cần nhập chính xác để tránh giao chậm hoặc thất bại.'] },
        { tieuDe: '2. Phí vận chuyển', noiDung: [
          `- Phí vận chuyển tiêu chuẩn: ${vnd(c.phiShip)} mỗi đơn.`,
          `- Miễn phí vận chuyển cho đơn có giá trị hàng từ ${vnd(c.mienPhiTu)} trở lên (sau khi trừ giảm giá, nếu có).`,
          'Phí vận chuyển được hiển thị rõ ở bước đặt hàng trước khi bạn xác nhận. Cửa hàng có thể thay đổi mức phí hoặc ngưỡng miễn phí theo từng chương trình, và áp dụng mức hiển thị tại thời điểm bạn đặt hàng.',
        ] },
        { tieuDe: '3. Thời gian giao hàng', noiDung: [
          'Thời gian giao dự kiến phụ thuộc khu vực và đơn vị vận chuyển, thường từ 2 đến 7 ngày làm việc kể từ khi đơn được xác nhận. Thời gian này là ước tính, có thể kéo dài khi gặp thiên tai, dịp lễ, khuyến mại lớn hoặc nguyên nhân bất khả kháng.',
          'Bạn sẽ nhận email và thông báo trên website mỗi khi trạng thái đơn thay đổi (xác nhận, đang giao, đã giao, hủy). Bạn cũng có thể tra cứu đơn tại trang "Tra cứu đơn hàng".',
        ] },
        { tieuDe: '4. Kiểm tra hàng khi nhận', noiDung: [
          '- Vui lòng kiểm tra tình trạng kiện hàng khi nhận. Nếu thấy móp méo, rách niêm phong, bạn có quyền từ chối nhận và liên hệ cửa hàng.',
          '- Nên quay video khi mở kiện hàng để làm bằng chứng nếu sản phẩm sai hoặc lỗi.',
          '- Với đơn COD, bạn thanh toán cho nhân viên giao hàng khi nhận hàng theo đúng số tiền hiển thị trên đơn.',
        ] },
        { tieuDe: '5. Giao hàng không thành công', noiDung: [
          'Nếu không liên lạc được hoặc không có người nhận sau nhiều lần giao, đơn có thể bị hoàn về cửa hàng. Khi đó cửa hàng sẽ liên hệ để giao lại (có thể thu thêm phí vận chuyển) hoặc hủy đơn và hoàn tiền nếu bạn đã thanh toán trước.',
        ] },
        { tieuDe: '6. Liên hệ', noiDung: lienHe(c) },
      ],
    },
    'thanh-toan': {
      tieuDe: 'Chính sách thanh toán',
      moTa: `Các hình thức thanh toán được hỗ trợ khi mua hàng tại ${ten}.`,
      muc: [
        { tieuDe: '1. Hình thức thanh toán', noiDung: [
          '- Thanh toán khi nhận hàng (COD): trả tiền mặt cho nhân viên giao hàng khi nhận được sản phẩm.',
          '- Chuyển khoản ngân hàng: quét mã QR hoặc chuyển khoản theo thông tin hiển thị trên trang thanh toán của đơn.',
        ] },
        { tieuDe: '2. Chuyển khoản', noiDung: [
          '- Bạn cần chuyển đúng số tiền và đúng nội dung chuyển khoản (mã thanh toán) hiển thị trên trang thanh toán. Hệ thống tự đối chiếu giao dịch dựa vào mã và số tiền.',
          `- Đơn chuyển khoản được giữ hàng trong ${c.hanThanhToanPhut} phút. Quá thời hạn mà chưa nhận được tiền, đơn tự động hủy và hàng được trả lại kho.`,
          '- Sai số tiền, sai nội dung, hoặc chuyển sau khi đơn đã hết hạn/bị hủy: giao dịch được chuyển cho nhân viên đối chiếu thủ công. Cửa hàng sẽ xác nhận đơn hoặc hoàn lại tiền sau khi kiểm tra.',
          '- Chuyển trùng nhiều lần cho cùng một đơn: lần đầu được ghi nhận, các lần sau được hoàn lại.',
        ] },
        { tieuDe: '3. Giá và hóa đơn', noiDung: [
          'Giá hiển thị bằng đồng Việt Nam (VND). Tổng thanh toán gồm tiền hàng, phí vận chuyển và trừ giảm giá (nếu có), được hiển thị trước khi bạn xác nhận đặt hàng. Giá được tính tại máy chủ vào thời điểm đặt hàng.',
          'Nếu cần hóa đơn, vui lòng liên hệ cửa hàng kèm thông tin xuất hóa đơn trong thời gian sớm nhất sau khi đặt hàng.',
        ] },
        { tieuDe: '4. Bảo mật thanh toán', noiDung: [
          'Cửa hàng không thu thập và không lưu số thẻ hay mật khẩu ngân hàng của bạn. Việc chuyển khoản được thực hiện trong ứng dụng ngân hàng của bạn. Cửa hàng nhận thông báo biến động số dư qua dịch vụ đối soát giao dịch ngân hàng để xác nhận đơn.',
          'Cửa hàng không bao giờ yêu cầu bạn cung cấp mã OTP hay mật khẩu ngân hàng. Hãy cảnh giác với các tin nhắn giả mạo.',
        ] },
        { tieuDe: '5. Mã giảm giá', noiDung: [
          'Mã giảm giá có điều kiện áp dụng riêng (đơn tối thiểu, thời hạn, số lượt dùng) được hiển thị kèm mã. Mỗi đơn áp dụng tối đa một mã. Cửa hàng có quyền từ chối hoặc thu hồi mã có dấu hiệu lạm dụng.',
        ] },
        { tieuDe: '6. Liên hệ', noiDung: lienHe(c) },
      ],
    },
    'dieu-khoan': {
      tieuDe: 'Điều khoản sử dụng',
      moTa: `Điều khoản áp dụng khi bạn truy cập website, tạo tài khoản và mua hàng tại ${ten}.`,
      muc: [
        { tieuDe: '1. Chấp thuận điều khoản', noiDung: [
          `Khi truy cập website, tạo tài khoản hoặc đặt hàng, bạn xác nhận đã đọc, hiểu và đồng ý với điều khoản này cùng các chính sách liên quan (đổi trả, vận chuyển, thanh toán, bảo vệ dữ liệu cá nhân). Nếu không đồng ý, vui lòng ngừng sử dụng website.`,
        ] },
        { tieuDe: '2. Thông tin người bán', noiDung: lienHe(c).concat([`- Mã số thuế: ${co(c.maSoThue)}`, `- Giấy đăng ký kinh doanh: ${co(c.giayPhep)}`, `- Người đại diện: ${co(c.nguoiDaiDien)}`]) },
        { tieuDe: '3. Tài khoản', noiDung: [
          '- Bạn cung cấp thông tin đúng, đầy đủ và cập nhật khi đăng ký; tài khoản cần xác thực email.',
          '- Bạn chịu trách nhiệm giữ bí mật mật khẩu và mọi hoạt động phát sinh từ tài khoản. Hãy báo cho cửa hàng ngay khi nghi ngờ bị truy cập trái phép.',
          '- Cửa hàng có quyền khóa hoặc xóa tài khoản có dấu hiệu gian lận, vi phạm điều khoản hoặc vi phạm pháp luật.',
        ] },
        { tieuDe: '4. Sản phẩm, giá và đơn hàng', noiDung: [
          '- Cửa hàng nỗ lực hiển thị chính xác hình ảnh, mô tả, màu sắc và size. Màu sắc thực tế có thể chênh lệch nhẹ do màn hình hiển thị.',
          '- Giá và tồn kho có thể thay đổi bất kỳ lúc nào. Đơn hàng chỉ có hiệu lực khi hệ thống ghi nhận đặt hàng thành công; cửa hàng có thể hủy đơn trong trường hợp hết hàng, sai giá do lỗi hiển thị rõ ràng hoặc nghi ngờ gian lận, và hoàn lại tiền đã nhận.',
          '- Gợi ý size trên website chỉ mang tính tham khảo, dựa trên số đo bạn cung cấp và bảng size của cửa hàng.',
        ] },
        { tieuDe: '5. Đánh giá và nội dung do người dùng đăng', noiDung: [
          'Bạn chỉ đăng nội dung trung thực, không vi phạm pháp luật, không xúc phạm người khác. Bạn cấp cho cửa hàng quyền hiển thị nội dung đó trên website. Cửa hàng có quyền ẩn hoặc xóa nội dung vi phạm.',
        ] },
        { tieuDe: '6. Trợ lý tư vấn và thử đồ bằng AI', noiDung: [
          '- Trợ lý tư vấn trả lời tự động bằng trí tuệ nhân tạo nên có thể chưa chính xác; thông tin giá, tồn kho và chính sách của cửa hàng là thông tin hiển thị chính thức trên website.',
          '- Tính năng thử đồ bằng AI tạo ảnh minh họa mang tính tham khảo, không đảm bảo giống hoàn toàn khi mặc thực tế. Bạn chỉ tải ảnh của chính mình hoặc ảnh bạn có quyền sử dụng. Xem thêm Chính sách bảo vệ dữ liệu cá nhân.',
        ] },
        { tieuDe: '7. Hành vi bị cấm', noiDung: [
          '- Dùng công cụ tự động để thu thập dữ liệu, gây quá tải hoặc tấn công hệ thống.',
          '- Mạo danh người khác, lợi dụng lỗi hệ thống hoặc mã giảm giá để trục lợi.',
          '- Sao chép hình ảnh, nội dung website cho mục đích thương mại khi chưa được cho phép.',
        ] },
        { tieuDe: '8. Sở hữu trí tuệ', noiDung: ['Logo, giao diện và nội dung do cửa hàng tạo ra thuộc quyền sở hữu của cửa hàng. Hình ảnh và nội dung thương hiệu bên thứ ba (nếu có) thuộc quyền của chủ sở hữu tương ứng.'] },
        { tieuDe: '9. Giới hạn trách nhiệm', noiDung: [
          'Cửa hàng không chịu trách nhiệm đối với thiệt hại phát sinh do sự kiện bất khả kháng, sự cố đường truyền, lỗi của bên thứ ba (ngân hàng, đơn vị vận chuyển, nền tảng AI), hoặc do bạn tự cung cấp sai thông tin. Quy định này không loại trừ các quyền mà pháp luật dành cho người tiêu dùng.',
        ] },
        { tieuDe: '10. Giải quyết khiếu nại và tranh chấp', noiDung: [
          '- Khiếu nại gửi đến cửa hàng qua thông tin liên hệ ở trên. Cửa hàng tiếp nhận, phản hồi và xử lý trong thời gian sớm nhất, ưu tiên thương lượng, hòa giải.',
          '- Nếu không hòa giải được, tranh chấp được giải quyết tại cơ quan có thẩm quyền theo pháp luật Việt Nam.',
        ] },
        { tieuDe: '11. Luật áp dụng và thay đổi điều khoản', noiDung: [
          'Điều khoản này được điều chỉnh bởi pháp luật Việt Nam. Cửa hàng có thể cập nhật điều khoản và đăng công khai trên website; việc tiếp tục sử dụng sau khi cập nhật được hiểu là bạn đồng ý với nội dung mới.',
        ] },
      ],
    },
    'bao-mat': {
      tieuDe: 'Chính sách bảo vệ dữ liệu cá nhân',
      moTa: `Cách ${ten} thu thập, sử dụng, lưu trữ và bảo vệ dữ liệu cá nhân của bạn, theo pháp luật Việt Nam về bảo vệ dữ liệu cá nhân.`,
      muc: [
        { tieuDe: '1. Bên kiểm soát dữ liệu', noiDung: lienHe(c) },
        { tieuDe: '2. Dữ liệu chúng tôi thu thập', noiDung: [
          '- Thông tin tài khoản: họ tên, email, số điện thoại, mật khẩu (chỉ lưu dạng mã băm, không lưu mật khẩu gốc).',
          '- Thông tin giao hàng: tên người nhận, số điện thoại, địa chỉ.',
          '- Thông tin đơn hàng và thanh toán: sản phẩm đã mua, giá trị, trạng thái, mã thanh toán, trạng thái giao dịch. Không lưu số thẻ hay thông tin đăng nhập ngân hàng.',
          '- Số đo cơ thể (chiều cao, cân nặng, vòng ngực, vòng eo, cỡ giày, giới tính): chỉ khi bạn tự nhập trong mục "Số đo" để được gợi ý size. Đây là thông tin tùy chọn.',
          '- Dữ liệu kỹ thuật: địa chỉ IP, thiết bị/trình duyệt khi đăng nhập (để bảo mật phiên đăng nhập và chống lạm dụng).',
          '- Đánh giá, danh sách yêu thích, nội dung bạn gửi qua trợ lý tư vấn và biểu mẫu liên hệ.',
          '- Ảnh bạn tải lên khi dùng tính năng thử đồ bằng AI (xem mục 6).',
        ] },
        { tieuDe: '3. Mục đích sử dụng', noiDung: [
          '- Tạo và quản lý tài khoản; xác thực email; khôi phục mật khẩu.',
          '- Xử lý đơn hàng, giao hàng, thanh toán, đổi trả, hoàn tiền và chăm sóc khách hàng.',
          '- Gợi ý size và sản phẩm phù hợp dựa trên số đo bạn cung cấp.',
          '- Gửi email giao dịch (xác nhận đơn, cập nhật trạng thái, xác thực tài khoản). Chúng tôi không gửi email quảng cáo nếu bạn chưa đồng ý.',
          '- Bảo mật hệ thống, phòng chống gian lận; thực hiện nghĩa vụ kế toán, thuế và các nghĩa vụ pháp lý khác.',
        ] },
        { tieuDe: '4. Cơ sở xử lý', noiDung: [
          'Chúng tôi xử lý dữ liệu dựa trên sự đồng ý của bạn (đánh dấu đồng ý khi đăng ký, khi dùng thử đồ bằng AI), để thực hiện hợp đồng mua bán, và để tuân thủ nghĩa vụ pháp lý. Bạn có thể rút lại sự đồng ý bất kỳ lúc nào (ví dụ xóa tài khoản), việc này không ảnh hưởng đến xử lý đã thực hiện trước đó.',
        ] },
        { tieuDe: '5. Chia sẻ dữ liệu cho bên thứ ba', noiDung: [
          'Chúng tôi chỉ chia sẻ ở mức cần thiết và không bán dữ liệu cá nhân của bạn:',
          '- Đơn vị vận chuyển: tên, số điện thoại, địa chỉ giao hàng, giá trị thu hộ (COD).',
          '- Dịch vụ đối soát thanh toán/ngân hàng: thông tin giao dịch chuyển khoản liên quan đến đơn của bạn.',
          '- Dịch vụ gửi email: địa chỉ email và nội dung email giao dịch.',
          '- Dịch vụ AI: xem mục 6.',
          '- Cơ quan nhà nước có thẩm quyền khi có yêu cầu hợp pháp.',
        ] },
        { tieuDe: '6. Trợ lý tư vấn và thử đồ bằng AI', noiDung: [
          '- Trợ lý tư vấn: nội dung bạn nhắn có thể được gửi tới nhà cung cấp mô hình ngôn ngữ (Google Gemini) để tạo câu trả lời. Khi bạn đã đăng nhập và có số đo, chỉ giới tính và size gợi ý được dùng; số đo chi tiết không gửi cho mô hình. Không nhập thông tin nhạy cảm (số thẻ, mật khẩu...) vào khung chat. Hội thoại chỉ lưu trong trình duyệt của bạn, không lưu trên máy chủ của cửa hàng.',
          '- Thử đồ bằng AI: ảnh của bạn và ảnh sản phẩm được gửi tới dịch vụ xử lý ảnh công khai bên thứ ba (Hugging Face Space) để tạo ảnh mặc thử, nên bạn phải đồng ý rõ ràng trước khi gửi. Chúng tôi xóa thông tin EXIF, không lưu ảnh gốc (xóa ngay sau khi xử lý), ảnh kết quả chỉ nằm trong bộ nhớ tạm và tự xóa sau một thời gian ngắn hoặc khi bạn bấm xóa. Chúng tôi không kiểm soát việc bên thứ ba xử lý ảnh trên hệ thống của họ; nếu bạn không muốn, đừng dùng tính năng này. Đây là dữ liệu hình ảnh cá nhân, vui lòng không tải ảnh của người khác khi chưa được họ đồng ý và không tải ảnh trẻ em.',
        ] },
        { tieuDe: '7. Cookie và lưu trữ trên trình duyệt', noiDung: [
          '- Cookie đăng nhập (httpOnly, SameSite=Lax): giữ phiên đăng nhập, mã script trên trang không đọc được. Đây là cookie cần thiết để hoạt động.',
          '- Mã phiên giỏ hàng: giữ giỏ hàng cho khách chưa đăng nhập.',
          '- Lưu trên trình duyệt (cookie/localStorage/sessionStorage): ngôn ngữ, giao diện sáng/tối, hội thoại với trợ lý tư vấn.',
          'Chúng tôi không dùng cookie theo dõi quảng cáo của bên thứ ba. Bạn có thể xóa hoặc chặn cookie trong trình duyệt, nhưng một số chức năng (đăng nhập, giỏ hàng) có thể không hoạt động.',
        ] },
        { tieuDe: '8. Thời gian lưu trữ', noiDung: [
          '- Dữ liệu tài khoản: lưu đến khi bạn xóa tài khoản.',
          '- Dữ liệu đơn hàng và giao dịch: lưu theo thời hạn mà pháp luật về kế toán, thuế quy định. Khi bạn xóa tài khoản, thông tin định danh bị xóa hoặc ẩn danh hóa, đơn hàng cũ được giữ lại để đáp ứng nghĩa vụ pháp lý.',
          '- Phiên đăng nhập hết hạn tự động; mã xác thực dùng một lần và có thời hạn ngắn.',
        ] },
        { tieuDe: '9. Quyền của bạn', noiDung: [
          'Bạn có quyền được biết, đồng ý hoặc rút lại đồng ý, truy cập, chỉnh sửa, xóa, hạn chế xử lý, phản đối xử lý và khiếu nại, khởi kiện theo quy định pháp luật. Bạn có thể tự thực hiện ngay trong mục "Tài khoản":',
          '- Xem và chỉnh sửa họ tên, số điện thoại, địa chỉ, số đo.',
          '- Tải về bản sao dữ liệu cá nhân của bạn.',
          '- Xóa tài khoản (cần nhập mật khẩu để xác nhận).',
          'Với các yêu cầu khác, vui lòng liên hệ qua thông tin ở mục 12. Chúng tôi phản hồi trong thời hạn theo quy định pháp luật.',
        ] },
        { tieuDe: '10. Bảo mật', noiDung: [
          '- Mật khẩu được băm bằng thuật toán một chiều; phiên đăng nhập dùng token ký số, refresh token lưu dạng băm và xoay vòng.',
          '- Kết nối được mã hóa bằng HTTPS khi website chạy trên tên miền; các dịch vụ nội bộ có tài khoản cơ sở dữ liệu riêng với quyền tối thiểu.',
          '- Không có hệ thống nào an toàn tuyệt đối. Khi xảy ra sự cố ảnh hưởng đến dữ liệu cá nhân, chúng tôi sẽ thông báo và xử lý theo quy định pháp luật.',
        ] },
        { tieuDe: '11. Dữ liệu của trẻ em', noiDung: ['Website không hướng đến người dưới 16 tuổi. Nếu bạn là cha mẹ hoặc người giám hộ và phát hiện trẻ đã cung cấp dữ liệu cá nhân, vui lòng liên hệ để chúng tôi xóa.'] },
        { tieuDe: '12. Liên hệ về dữ liệu cá nhân', noiDung: lienHe(c) },
        { tieuDe: '13. Thay đổi chính sách', noiDung: ['Chúng tôi có thể cập nhật chính sách này và đăng công khai trên website kèm ngày cập nhật. Với thay đổi quan trọng, chúng tôi sẽ thông báo hoặc xin lại sự đồng ý khi pháp luật yêu cầu.'] },
      ],
    },
    'lien-he': {
      tieuDe: 'Thông tin cửa hàng',
      moTa: 'Thông tin về đơn vị bán hàng và cách liên hệ, theo quy định về thông tin trên website thương mại điện tử.',
      muc: [
        { tieuDe: 'Đơn vị bán hàng', noiDung: [
          `- Tên website: ${ten}${c.webUrl ? ` (${c.webUrl})` : ''}`,
          `- Tên pháp nhân / hộ kinh doanh: ${co(c.tenPhapNhan)}`,
          `- Mã số thuế: ${co(c.maSoThue)}`,
          `- Giấy chứng nhận đăng ký kinh doanh: ${co(c.giayPhep)}`,
          `- Người đại diện: ${co(c.nguoiDaiDien)}`,
        ] },
        { tieuDe: 'Liên hệ', noiDung: lienHe(c) },
        { tieuDe: 'Tiếp nhận khiếu nại', noiDung: [
          'Mọi phản ánh về sản phẩm, đơn hàng, thanh toán và dữ liệu cá nhân xin gửi qua email hoặc số điện thoại ở trên, kèm mã đơn hàng nếu có. Chúng tôi sẽ phản hồi trong thời gian sớm nhất và ưu tiên giải quyết bằng thương lượng. Xem thêm: Điều khoản sử dụng, Chính sách đổi trả, Chính sách bảo vệ dữ liệu cá nhân.',
        ] },
      ],
    },
  };
  return trang[slug] || null;
}
