import { notFound } from 'next/navigation';
import type { Metadata } from 'next';
import Link from 'next/link';
import { tenCuaHang } from '@/lib/api';
import { layCauHinhPhapLy, noiDungPhapLy, NGAY_CAP_NHAT } from '@/lib/phap-ly';

// Số liệu và thông tin pháp nhân đọc lúc chạy từ biến môi trường (xem .env), không cần build lại khi đổi.
export const dynamic = 'force-dynamic';

type Ngu = { params: Promise<{ slug: string }> };
const cauHinh = () => layCauHinhPhapLy(process.env, tenCuaHang);

export async function generateMetadata({ params }: Ngu): Promise<Metadata> {
  const { slug } = await params;
  return { title: noiDungPhapLy(slug, cauHinh())?.tieuDe || 'Chính sách' };
}

const LIEN_KET: [string, string][] = [
  ['doi-tra', 'Đổi trả'], ['van-chuyen', 'Vận chuyển'], ['thanh-toan', 'Thanh toán'],
  ['dieu-khoan', 'Điều khoản sử dụng'], ['bao-mat', 'Bảo vệ dữ liệu cá nhân'], ['lien-he', 'Thông tin cửa hàng'],
];

function NoiDung({ dong }: { dong: string[] }) {
  const khoi: ({ ds: string[] } | { doan: string })[] = [];
  for (const d of dong) {
    if (d.startsWith('- ')) {
      const cuoi = khoi[khoi.length - 1];
      if (cuoi && 'ds' in cuoi) cuoi.ds.push(d.slice(2)); else khoi.push({ ds: [d.slice(2)] });
    } else khoi.push({ doan: d });
  }
  return <>{khoi.map((k, i) => 'ds' in k ? <ul key={i}>{k.ds.map((x, j) => <li key={j}>{x}</li>)}</ul> : <p key={i}>{k.doan}</p>)}</>;
}

export default async function ChinhSach({ params }: Ngu) {
  const { slug } = await params;
  const nd = noiDungPhapLy(slug, cauHinh());
  if (!nd) notFound();
  return (
    <article className="bai-viet">
      <h1>{nd.tieuDe}</h1>
      <p className="mo">{nd.moTa}</p>
      <p className="nho">Cập nhật lần cuối: {NGAY_CAP_NHAT}</p>
      {nd.muc.map((m) => <section key={m.tieuDe}><h2>{m.tieuDe}</h2><NoiDung dong={m.noiDung} /></section>)}
      <nav className="nho" style={{ marginTop: 32, display: 'flex', flexWrap: 'wrap', gap: '6px 16px' }} aria-label="Chính sách khác">
        {LIEN_KET.filter(([s]) => s !== slug).map(([s, t]) => <Link key={s} href={`/policies/${s}`}>{t}</Link>)}
      </nav>
    </article>
  );
}
