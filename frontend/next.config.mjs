/** @type {import('next').NextConfig} */
const cauHinh = {
  output: 'standalone',
  poweredByHeader: false,
  reactStrictMode: true,
  // Trang gợi ý size riêng đã gộp vào hồ sơ (cần đăng nhập)
  async redirects() {
    return [
      { source: '/size-guide', destination: '/account/size', permanent: true },
      // Thông báo cũ đã lưu trong CSDL trỏ tới /orders/<mã>; trang thật nằm ở /account/orders/<mã>
      { source: '/orders/:ma', destination: '/account/orders/:ma', permanent: false },
    ];
  },
};
export default cauHinh;
