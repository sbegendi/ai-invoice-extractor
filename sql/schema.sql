-- Supabase / Postgres table the workflow writes to (one row per invoice line).
create table faturalar_test (
  id            bigint generated always as identity primary key,
  created_at    timestamptz not null default now(),
  fatura_no     text,
  tarih         date,
  tedarikci     text,
  santiye       text,
  kalem         text,
  miktar        numeric,
  birim         text,
  birim_fiyat   numeric,
  tutar         numeric,
  genel_toplam  numeric,
  kontrol       text      -- 'OK' or 'KONTROL ET'
);

-- The n8n Supabase node uses the service_role key.
grant select, insert, update, delete on table public.faturalar_test to service_role;
grant usage, select on all sequences in schema public to service_role;
