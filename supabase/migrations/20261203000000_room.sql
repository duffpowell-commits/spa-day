create table public.rooms (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now()
);
create table public.room_members (
 room_id uuid not null references public.rooms(id) on delete cascade,
 user_id uuid not null references auth.users(id) on delete cascade,
 outfit smallint not null default 0 check (outfit between 0 and 2),
 x real not null default 0.3 check (x between 0 and 1),
 y real not null default 0.5 check (y between 0 and 1),
 primary key(room_id, user_id)
);
alter table public.rooms enable row level security;
alter table public.room_members enable row level security;
revoke all on public.rooms, public.room_members from anon, authenticated;
grant select on public.room_members to authenticated;
grant update(outfit,x,y) on public.room_members to authenticated;

create function public.is_room_member(target uuid) returns boolean
language sql stable security definer set search_path = '' as $$
 select exists(select 1 from public.room_members where room_id=target and user_id=auth.uid())
$$;
revoke all on function public.is_room_member(uuid) from public;
grant execute on function public.is_room_member(uuid) to authenticated;

create policy member_reads on public.room_members for select to authenticated
 using (public.is_room_member(room_id));
create policy own_updates on public.room_members for update to authenticated
 using (user_id=auth.uid()) with check (user_id=auth.uid());

create function public.create_room() returns uuid
language plpgsql security definer set search_path = '' as $$
declare rid uuid;
begin
 if auth.uid() is null then raise exception 'Authentication required'; end if;
 insert into public.rooms default values returning id into rid;
 insert into public.room_members(room_id,user_id) values(rid,auth.uid());
 return rid;
end $$;

create function public.join_room(target uuid) returns uuid
language plpgsql security definer set search_path = '' as $$
begin
 if auth.uid() is null then raise exception 'Authentication required'; end if;
 perform id from public.rooms where id=target for update;
 if not found then raise exception 'Room unavailable'; end if;
 if exists(select 1 from public.room_members where room_id=target and user_id=auth.uid()) then
  return target;
 end if;
 if (select count(*) from public.room_members where room_id=target) >= 2 then
  raise exception 'Room unavailable';
 end if;
 insert into public.room_members(room_id,user_id,x) values(target,auth.uid(),0.7);
 return target;
end $$;
revoke all on function public.create_room(), public.join_room(uuid) from public;
grant execute on function public.create_room(), public.join_room(uuid) to authenticated;
