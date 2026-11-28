'use client';
import { useEffect, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';

// Hộp thoại dựng thẳng vào <body>: nếu để trong cây trang, hiệu ứng chuyển trang (transform/filter ở .chuyen-trang)
// sẽ biến vùng đó thành hệ quy chiếu của position: fixed và hộp thoại bị lệch/cắt.
export default function HopThoai({ tieuDe, dong, children, rong }: { tieuDe: string; dong: () => void; children: ReactNode; rong?: boolean }) {
  const [daGan, setDaGan] = useState(false);
  useEffect(() => {
    setDaGan(true);
    const cu = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const phim = (e: KeyboardEvent) => { if (e.key === 'Escape') dong(); };
    window.addEventListener('keydown', phim);
    return () => { document.body.style.overflow = cu; window.removeEventListener('keydown', phim); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  if (!daGan) return null;
  return createPortal(
    <div className="lop-phu" onMouseDown={(e) => { if (e.target === e.currentTarget) dong(); }} role="dialog" aria-modal="true" aria-label={tieuDe}>
      <div className={'hop-thoai' + (rong ? ' rong' : '')}>
        <div className="hang giua-hang" style={{ marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>{tieuDe}</h2>
          <button type="button" className="nut-icon" onClick={dong} aria-label="Đóng">✕</button>
        </div>
        {children}
      </div>
    </div>,
    document.body,
  );
}
