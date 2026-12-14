-- Chạy trong Supabase: SQL Editor -> New query -> dán -> Run
create table if not exists public.order_history (
    id          bigint generated always as identity primary key,
    thoi_gian   timestamptz not null default now(),
    ban         text        not null,
    ten_mon     text        not null,
    don_gia     integer     not null,
    so_luong    integer     not null check (so_luong > 0),
    thanh_tien  bigint      not null
);

create index if not exists order_history_thoi_gian_idx on public.order_history (thoi_gian);

-- Bật RLS và không tạo policy: chỉ app (dùng secret key) đọc/ghi được,
-- người ngoài cầm publishable/anon key không xem được doanh thu.
alter table public.order_history enable row level security;
