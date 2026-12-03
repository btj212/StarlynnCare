-- DRAFT, NOT APPLIED. Blake applies this. Do not run it from an agent session.
-- Two peer layers, both inside the same state and bed-size group
-- (null or <=24 small, <=60 medium, <=100 large, else xl):
--   overall: every publishable home, memory-care labeled or not
--   memory-care: publishable homes with serves_memory_care true
--     (null counts as false). Computed only when this home is memory-care
--     labeled, so a non-memory-care payload has no memory-care cohort.
-- Below 10 peers, the page uses the existing empty state for that layer.
-- This does not widen into another size group or into the other layer.
-- Header-row exclusion, the narrow tie rule, the 36-month window, and
-- has_inspections match 0088. Letter grades are still computed and still
-- not printed. There is no standalone-versus-mixed memory-care field.

CREATE OR REPLACE FUNCTION public.facility_snapshot(p_facility_id uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  v_fac       record;
  v_bucket    text;
  v_since36   date := (current_date - interval '36 months')::date;
  v_since12   date := (current_date - interval '12 months')::date;

  v_peers     uuid[];

  v_mc_peers   uuid[];
  v_mc_n       int := 0;
  v_overall_n  int := 0;
  v_saved_peers uuid[];
  v_overall_metrics jsonb;
  v_mc_metrics jsonb;
  v_overall_grade jsonb;
  v_mc_grade jsonb;
  v_overall_measured boolean := true;
  v_mc_measured boolean := true;
  v_peer_n    int  := 0;
  v_fallback  int  := 0;
  v_peer_def  text;

  v_sev_val   numeric := 0;
  v_rep_val   numeric := 0;
  v_freq_val  numeric;        -- NULL when no routine inspections
  v_traj_val  numeric := 0;
  v_sev_med   numeric := 0;
  v_rep_med   numeric := 0;
  v_freq_med  numeric;        -- NULL when no peers have routine inspections
  v_traj_med  numeric := 0;
  v_sev_pct   int;
  v_rep_pct   int;
  v_freq_pct  int;            -- NULL when no routine inspections
  v_traj_pct  int;

  v_composite      int;
  v_letter         text;
  v_has_insp       boolean := false;
  v_severity_measured boolean := true;
  v_window_n   int := 0;
  v_uncoded_n  int := 0;

  v_traj_json  jsonb;
  v_heat_json  jsonb;
  v_quote_json jsonb;
begin
  -- ── Load facility ──────────────────────────────────────
  select * into v_fac from facilities where id = p_facility_id;
  if not found then return null; end if;

  v_bucket := case
    when v_fac.beds is null or v_fac.beds <= 24 then 'small'
    when v_fac.beds <= 60  then 'medium'
    when v_fac.beds <= 100 then 'large'
    else 'xl'
  end;

  -- ── 1. Two peer layers, same state and size group ──
  select array_agg(id)
  into   v_peers
  from   facilities
  where  state_code = v_fac.state_code
    and  publishable = true
    and  (case when beds is null or beds <= 24 then 'small'
               when beds <= 60  then 'medium'
               when beds <= 100 then 'large'
               else 'xl' end) = v_bucket;
  v_peer_n := coalesce(array_length(v_peers, 1), 0);
  v_overall_n := v_peer_n;
  v_fallback := 0;

  if coalesce(v_fac.serves_memory_care, false) then
    select array_agg(id)
    into   v_mc_peers
    from   facilities
    where  state_code = v_fac.state_code
      and  publishable = true
      and  coalesce(serves_memory_care, false)
      and  (case when beds is null or beds <= 24 then 'small'
                 when beds <= 60  then 'medium'
                 when beds <= 100 then 'large'
                 else 'xl' end) = v_bucket;
    v_mc_n := coalesce(array_length(v_mc_peers, 1), 0);
  end if;

  v_peer_def := coalesce(v_fac.state_code, '?')
    || ' / ' || v_bucket || ' beds / licensed';

  -- ── 2. Metrics + percentiles ───────────────────────────
  select exists(
    select 1 from inspections
    where  facility_id      = p_facility_id
      and  inspection_date >= v_since36
  ) into v_has_insp;

  with
  eff_beds as (
    select id,
           greatest(coalesce(beds, 1), 1)::numeric as b
    from   facilities
    where  id = any(v_peers)
  ),
  window_defs as (
    select i.facility_id,
           i.id           as inspection_id,
           i.inspection_date,
           d.code,
           coalesce(
             d.severity,
             case
               when d.immediate_jeopardy  then 4
               when d.class = 'Type A'    then 3
               when d.class = 'Type B'    then 2
               else 1
             end
           )              as eff_sev
    from   deficiencies d
    join   inspections  i on i.id = d.inspection_id
    where  i.facility_id     = any(v_peers)
      and  i.inspection_date >= v_since36
      and  (
        d.code is null
        or btrim(d.code) = ''
        or not (
          upper(btrim(d.code)) ~ '^[A-Z]0000$'
          or upper(btrim(d.code)) in ('C0010', 'M9999')
        )
      )
  ),
  repeat_reg_counts as (
    select facility_id, code
    from   window_defs
    where  code is not null
    group  by facility_id, code
    having count(distinct inspection_id) >= 3
  ),
  insp_counts as (
    -- Routine visits only — complaint investigations are already captured
    -- in severity; excluding them prevents double-penalising.
    -- A facility with ic.n = NULL/0 gets freq_raw = NULL (not 0) so it
    -- is not falsely ranked as "best" on frequency.
    select facility_id,
           count(*)::numeric as n
    from   inspections
    where  facility_id     = any(v_peers)
      and  inspection_date >= v_since36
      and  not is_complaint
    group  by facility_id
  ),
  sev_aggs as (
    select wd.facility_id,
           sum(case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end)::numeric  as total_wt,
           count(*)::numeric                                                                       as def_n,
           sum(case when exists(
                 select 1 from repeat_reg_counts rrc
                 where  rrc.facility_id = wd.facility_id
                   and  rrc.code        = wd.code
               ) then 1 else 0 end)::numeric                                                      as repeat_n,
           sum(case when wd.inspection_date >= v_since12
                    then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                    else 0 end)::numeric                                                           as wt_12,
           sum(case when wd.inspection_date <  v_since12
                    then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                    else 0 end)::numeric                                                           as wt_prior
    from   window_defs wd
    group  by wd.facility_id
  ),
  raw_metrics as (
    select eb.id,
           coalesce(sa.total_wt, 0) / eb.b                                    as sev_raw,
           case when coalesce(sa.def_n, 0) > 0
                then sa.repeat_n / sa.def_n else 0 end                         as rep_raw,
           -- FIX: NULL instead of 0 when no routine inspections exist.
           -- 0 was previously interpreted as "best performer", masking the
           -- fact that we simply have no routine-visit denominator.
           case when coalesce(ic.n, 0) > 0
                then coalesce(sa.def_n, 0) / ic.n else null end                as freq_raw,
           (coalesce(sa.wt_12, 0) - coalesce(sa.wt_prior, 0)) / eb.b          as traj_raw
    from   eff_beds eb
    left join sev_aggs    sa on sa.facility_id = eb.id
    left join insp_counts ic on ic.facility_id = eb.id
  ),
  peer_medians as (
    select percentile_cont(0.5) within group (order by sev_raw)                              as sev_med,
           percentile_cont(0.5) within group (order by rep_raw)                              as rep_med,
           -- Exclude NULL freq_raw so the peer median is computed only over
           -- facilities that actually have routine inspection data.
           percentile_cont(0.5) within group (order by freq_raw) filter (where freq_raw is not null) as freq_med,
           percentile_cont(0.5) within group (order by traj_raw)                             as traj_med
    from   raw_metrics
  ),
  ranked as (
    -- Null when fewer than 2 peers have a value, or every peer with a
    -- value has the same value. Otherwise (1 - percent_rank()) * 100,
    -- lower raw value = better. Frequency orders only peers with a value.
    select id, sev_raw, rep_raw, freq_raw, traj_raw,
           case when count(sev_raw) over () < 2
                  or min(sev_raw) over () = max(sev_raw) over ()
                  or sev_raw is null
                then null
                else round((1 - percent_rank() over (order by sev_raw)) * 100)::int
           end as sev_pct,
           case when count(rep_raw) over () < 2
                  or min(rep_raw) over () = max(rep_raw) over ()
                  or rep_raw is null
                then null
                else round((1 - percent_rank() over (order by rep_raw)) * 100)::int
           end as rep_pct,
           case when count(freq_raw) over () < 2
                  or min(freq_raw) over () = max(freq_raw) over ()
                  or freq_raw is null
                then null
                else round((1 - percent_rank() over (partition by (freq_raw is null) order by freq_raw)) * 100)::int
           end as freq_pct,
           case when count(traj_raw) over () < 2
                  or min(traj_raw) over () = max(traj_raw) over ()
                  or traj_raw is null
                then null
                else round((1 - percent_rank() over (order by traj_raw)) * 100)::int
           end as traj_pct
    from   raw_metrics
  )
  select r.sev_raw, r.rep_raw, r.freq_raw, r.traj_raw,
         r.sev_pct, r.rep_pct, r.freq_pct, r.traj_pct,
         pm.sev_med, pm.rep_med, pm.freq_med, pm.traj_med
  into   v_sev_val, v_rep_val, v_freq_val, v_traj_val,
         v_sev_pct, v_rep_pct, v_freq_pct, v_traj_pct,
         v_sev_med, v_rep_med, v_freq_med, v_traj_med
  from   ranked       r
  cross join peer_medians pm
  where  r.id = p_facility_id;

  -- Findings with no class and no severity are not a severity of 1.
  -- Half or more uncoded in this peer group means the rank is not real.
  select count(*)::int,
         count(*) filter (
           where d.severity is null
             and d.class is null
             and not coalesce(d.immediate_jeopardy, false)
         )::int
  into v_window_n, v_uncoded_n
  from deficiencies d
  join inspections i on i.id = d.inspection_id
  where i.facility_id = any(v_peers)
    and i.inspection_date >= v_since36
    and (
      d.code is null
      or btrim(d.code) = ''
      or not (
        upper(btrim(d.code)) ~ '^[A-Z]0000$'
        or upper(btrim(d.code)) in ('C0010', 'M9999')
      )
    );

  if v_window_n > 0 and v_uncoded_n * 2 >= v_window_n then
    v_severity_measured := false;
    v_sev_pct := null;
  end if;

  -- ── 3. Grade ──────────────────────────────────────────
  -- Severity is still required. The composite is the plain average of
  -- whichever of severity, repeat, and frequency are non-null.
  if v_sev_pct is not null and v_has_insp then
    v_composite := (
      select round(avg(x))::int
      from unnest(array[v_sev_pct, v_rep_pct, v_freq_pct]) as t(x)
      where x is not null
    );
    v_letter := case
      when v_composite >= 90 then 'A'
      when v_composite >= 80 then 'A−'
      when v_composite >= 70 then 'B'
      when v_composite >= 60 then 'B−'
      when v_composite >= 50 then 'C'
      when v_composite >= 40 then 'C−'
      when v_composite >= 30 then 'D'
      else 'F'
    end;
  end if;

  v_overall_metrics := jsonb_build_object(
    'severity',   jsonb_build_object(
                    'value',       round(v_sev_val::numeric, 4),
                    'percentile',  v_sev_pct,
                    'peer_median', round(v_sev_med::numeric, 4)),
    'repeats',    jsonb_build_object(
                    'value',       round(v_rep_val::numeric, 4),
                    'percentile',  v_rep_pct,
                    'peer_median', round(v_rep_med::numeric, 4)),
    'frequency',  jsonb_build_object(
                    'value',       v_freq_val,
                    'percentile',  v_freq_pct,
                    'peer_median', v_freq_med),
    'trajectory', jsonb_build_object(
                    'value',       round(v_traj_val::numeric, 4),
                    'percentile',  v_traj_pct,
                    'peer_median', round(v_traj_med::numeric, 4))
  );
  v_overall_grade := case
    when v_letter is not null then jsonb_build_object(
      'letter', v_letter,
      'composite_percentile', v_composite)
    else null
  end;
  v_overall_measured := v_severity_measured;
  v_saved_peers := v_peers;

  if v_mc_n > 0 then
    v_peers := v_mc_peers;
    v_peer_n := v_mc_n;
    v_severity_measured := true;
    v_letter := null;
    v_composite := null;

    -- ── 2. Metrics + percentiles ───────────────────────────
    select exists(
      select 1 from inspections
      where  facility_id      = p_facility_id
        and  inspection_date >= v_since36
    ) into v_has_insp;

    with
    eff_beds as (
      select id,
             greatest(coalesce(beds, 1), 1)::numeric as b
      from   facilities
      where  id = any(v_peers)
    ),
    window_defs as (
      select i.facility_id,
             i.id           as inspection_id,
             i.inspection_date,
             d.code,
             coalesce(
               d.severity,
               case
                 when d.immediate_jeopardy  then 4
                 when d.class = 'Type A'    then 3
                 when d.class = 'Type B'    then 2
                 else 1
               end
             )              as eff_sev
      from   deficiencies d
      join   inspections  i on i.id = d.inspection_id
      where  i.facility_id     = any(v_peers)
        and  i.inspection_date >= v_since36
        and  (
          d.code is null
          or btrim(d.code) = ''
          or not (
            upper(btrim(d.code)) ~ '^[A-Z]0000$'
            or upper(btrim(d.code)) in ('C0010', 'M9999')
          )
        )
    ),
    repeat_reg_counts as (
      select facility_id, code
      from   window_defs
      where  code is not null
      group  by facility_id, code
      having count(distinct inspection_id) >= 3
    ),
    insp_counts as (
      -- Routine visits only — complaint investigations are already captured
      -- in severity; excluding them prevents double-penalising.
      -- A facility with ic.n = NULL/0 gets freq_raw = NULL (not 0) so it
      -- is not falsely ranked as "best" on frequency.
      select facility_id,
             count(*)::numeric as n
      from   inspections
      where  facility_id     = any(v_peers)
        and  inspection_date >= v_since36
        and  not is_complaint
      group  by facility_id
    ),
    sev_aggs as (
      select wd.facility_id,
             sum(case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end)::numeric  as total_wt,
             count(*)::numeric                                                                       as def_n,
             sum(case when exists(
                   select 1 from repeat_reg_counts rrc
                   where  rrc.facility_id = wd.facility_id
                     and  rrc.code        = wd.code
                 ) then 1 else 0 end)::numeric                                                      as repeat_n,
             sum(case when wd.inspection_date >= v_since12
                      then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                      else 0 end)::numeric                                                           as wt_12,
             sum(case when wd.inspection_date <  v_since12
                      then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                      else 0 end)::numeric                                                           as wt_prior
      from   window_defs wd
      group  by wd.facility_id
    ),
    raw_metrics as (
      select eb.id,
             coalesce(sa.total_wt, 0) / eb.b                                    as sev_raw,
             case when coalesce(sa.def_n, 0) > 0
                  then sa.repeat_n / sa.def_n else 0 end                         as rep_raw,
             -- FIX: NULL instead of 0 when no routine inspections exist.
             -- 0 was previously interpreted as "best performer", masking the
             -- fact that we simply have no routine-visit denominator.
             case when coalesce(ic.n, 0) > 0
                  then coalesce(sa.def_n, 0) / ic.n else null end                as freq_raw,
             (coalesce(sa.wt_12, 0) - coalesce(sa.wt_prior, 0)) / eb.b          as traj_raw
      from   eff_beds eb
      left join sev_aggs    sa on sa.facility_id = eb.id
      left join insp_counts ic on ic.facility_id = eb.id
    ),
    peer_medians as (
      select percentile_cont(0.5) within group (order by sev_raw)                              as sev_med,
             percentile_cont(0.5) within group (order by rep_raw)                              as rep_med,
             -- Exclude NULL freq_raw so the peer median is computed only over
             -- facilities that actually have routine inspection data.
             percentile_cont(0.5) within group (order by freq_raw) filter (where freq_raw is not null) as freq_med,
             percentile_cont(0.5) within group (order by traj_raw)                             as traj_med
      from   raw_metrics
    ),
    ranked as (
      -- Null when fewer than 2 peers have a value, or every peer with a
      -- value has the same value. Otherwise (1 - percent_rank()) * 100,
      -- lower raw value = better. Frequency orders only peers with a value.
      select id, sev_raw, rep_raw, freq_raw, traj_raw,
             case when count(sev_raw) over () < 2
                    or min(sev_raw) over () = max(sev_raw) over ()
                    or sev_raw is null
                  then null
                  else round((1 - percent_rank() over (order by sev_raw)) * 100)::int
             end as sev_pct,
             case when count(rep_raw) over () < 2
                    or min(rep_raw) over () = max(rep_raw) over ()
                    or rep_raw is null
                  then null
                  else round((1 - percent_rank() over (order by rep_raw)) * 100)::int
             end as rep_pct,
             case when count(freq_raw) over () < 2
                    or min(freq_raw) over () = max(freq_raw) over ()
                    or freq_raw is null
                  then null
                  else round((1 - percent_rank() over (partition by (freq_raw is null) order by freq_raw)) * 100)::int
             end as freq_pct,
             case when count(traj_raw) over () < 2
                    or min(traj_raw) over () = max(traj_raw) over ()
                    or traj_raw is null
                  then null
                  else round((1 - percent_rank() over (order by traj_raw)) * 100)::int
             end as traj_pct
      from   raw_metrics
    )
    select r.sev_raw, r.rep_raw, r.freq_raw, r.traj_raw,
           r.sev_pct, r.rep_pct, r.freq_pct, r.traj_pct,
           pm.sev_med, pm.rep_med, pm.freq_med, pm.traj_med
    into   v_sev_val, v_rep_val, v_freq_val, v_traj_val,
           v_sev_pct, v_rep_pct, v_freq_pct, v_traj_pct,
           v_sev_med, v_rep_med, v_freq_med, v_traj_med
    from   ranked       r
    cross join peer_medians pm
    where  r.id = p_facility_id;

    -- Findings with no class and no severity are not a severity of 1.
    -- Half or more uncoded in this peer group means the rank is not real.
    select count(*)::int,
           count(*) filter (
             where d.severity is null
               and d.class is null
               and not coalesce(d.immediate_jeopardy, false)
           )::int
    into v_window_n, v_uncoded_n
    from deficiencies d
    join inspections i on i.id = d.inspection_id
    where i.facility_id = any(v_peers)
      and i.inspection_date >= v_since36
      and (
        d.code is null
        or btrim(d.code) = ''
        or not (
          upper(btrim(d.code)) ~ '^[A-Z]0000$'
          or upper(btrim(d.code)) in ('C0010', 'M9999')
        )
      );

    if v_window_n > 0 and v_uncoded_n * 2 >= v_window_n then
      v_severity_measured := false;
      v_sev_pct := null;
    end if;

    -- ── 3. Grade ──────────────────────────────────────────
    -- Severity is still required. The composite is the plain average of
    -- whichever of severity, repeat, and frequency are non-null.
    if v_sev_pct is not null and v_has_insp then
      v_composite := (
        select round(avg(x))::int
        from unnest(array[v_sev_pct, v_rep_pct, v_freq_pct]) as t(x)
        where x is not null
      );
      v_letter := case
        when v_composite >= 90 then 'A'
        when v_composite >= 80 then 'A−'
        when v_composite >= 70 then 'B'
        when v_composite >= 60 then 'B−'
        when v_composite >= 50 then 'C'
        when v_composite >= 40 then 'C−'
        when v_composite >= 30 then 'D'
        else 'F'
      end;
    end if;

    v_mc_metrics := jsonb_build_object(
      'severity',   jsonb_build_object(
                      'value',       round(v_sev_val::numeric, 4),
                      'percentile',  v_sev_pct,
                      'peer_median', round(v_sev_med::numeric, 4)),
      'repeats',    jsonb_build_object(
                      'value',       round(v_rep_val::numeric, 4),
                      'percentile',  v_rep_pct,
                      'peer_median', round(v_rep_med::numeric, 4)),
      'frequency',  jsonb_build_object(
                      'value',       v_freq_val,
                      'percentile',  v_freq_pct,
                      'peer_median', v_freq_med),
      'trajectory', jsonb_build_object(
                      'value',       round(v_traj_val::numeric, 4),
                      'percentile',  v_traj_pct,
                      'peer_median', round(v_traj_med::numeric, 4))
    );
    v_mc_grade := case
      when v_letter is not null then jsonb_build_object(
        'letter', v_letter,
        'composite_percentile', v_composite)
      else null
    end;
    v_mc_measured := v_severity_measured;
  end if;

  v_peers := v_saved_peers;
  v_peer_n := v_overall_n;

  -- ── 4. Trajectory series (24 months) ─────────────────
  select jsonb_agg(
    jsonb_build_object(
      'month',             to_char(m.ms, 'YYYY-MM'),
      'facility_score',    coalesce(fac_m.score, 0),
      'peer_median_score', coalesce(peer_m.med,  0)
    ) order by m.ms
  )
  into   v_traj_json
  from (
    select generate_series(
      date_trunc('month', current_date - interval '23 months'),
      date_trunc('month', current_date),
      interval '1 month'
    )::date as ms
  ) m
  left join lateral (
    select coalesce(sum(
      case coalesce(d.severity,
                    case when d.immediate_jeopardy then 4
                         when d.class = 'Type A'   then 3
                         when d.class = 'Type B'   then 2
                         else 1 end)
        when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
    ), 0) as score
    from   deficiencies d
    join   inspections  i on i.id = d.inspection_id
    where  i.facility_id = p_facility_id
      and  date_trunc('month', i.inspection_date)::date = m.ms
  ) fac_m on true
  left join lateral (
    select percentile_cont(0.5) within group (order by ps.s) as med
    from (
      select i2.facility_id,
             coalesce(sum(
               case coalesce(d2.severity,
                             case when d2.immediate_jeopardy then 4
                                  when d2.class = 'Type A'   then 3
                                  when d2.class = 'Type B'   then 2
                                  else 1 end)
                 when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
             ), 0) as s
      from   inspections  i2
      left join deficiencies d2 on d2.inspection_id = i2.id
      where  i2.facility_id     = any(v_peers)
        and  date_trunc('month', i2.inspection_date)::date = m.ms
      group  by i2.facility_id
    ) ps
  ) peer_m on true;

  -- ── 5. Heatmap (4×3 grid) ─────────────────────────────
  select jsonb_agg(
    jsonb_build_object(
      'severity', h.eff_sev,
      'scope',    h.eff_scope,
      'count',    h.cnt,
      'tags',     h.tags
    )
  )
  into   v_heat_json
  from (
    select
      coalesce(d.severity,
               case when d.immediate_jeopardy then 4
                    when d.class = 'Type A'   then 3
                    when d.class = 'Type B'   then 2
                    else 1 end)                         as eff_sev,
      coalesce(d.scope, 'isolated')                     as eff_scope,
      count(*)                                          as cnt,
      jsonb_agg(
        distinct coalesce(nullif(d.ftag, ''), nullif(d.code, ''))
        order by coalesce(nullif(d.ftag, ''), nullif(d.code, ''))
      ) filter (
        where coalesce(nullif(d.ftag, ''), nullif(d.code, '')) is not null
      )                                                 as tags
    from   deficiencies d
    join   inspections  i on i.id = d.inspection_id
    where  i.facility_id     = p_facility_id
      and  i.inspection_date >= v_since36
    group  by eff_sev, eff_scope
  ) h
  where h.eff_sev   between 1 and 4
    and h.eff_scope in ('isolated', 'pattern', 'widespread');

  -- ── 6. Pull quote (most severe, most recent) ──────────
  select jsonb_build_object(
    'date', i.inspection_date::text,
    'tag',  coalesce(nullif(d.ftag, ''), nullif(d.code, '')),
    'text', d.inspector_narrative
  )
  into   v_quote_json
  from   deficiencies d
  join   inspections  i on i.id = d.inspection_id
  where  i.facility_id     = p_facility_id
    and  i.inspection_date >= v_since36
    and  d.inspector_narrative is not null
    and  d.inspector_narrative <> ''
  order  by
    coalesce(d.severity,
             case when d.immediate_jeopardy then 4
                  when d.class = 'Type A'   then 3
                  when d.class = 'Type B'   then 2
                  else 1 end) desc,
    i.inspection_date desc
  limit  1;

  -- ── 7. Assemble + return ───────────────────────────────
  return jsonb_build_object(
    'facility', jsonb_build_object(
      'id',           v_fac.id,
      'name',         v_fac.name,
      'beds',         v_fac.beds,
      'state_code',   v_fac.state_code,
      'license_type', v_fac.license_type
    ),
    'peer_set', jsonb_build_object(
      'definition',    v_peer_def,
      'n',             v_overall_n,
      'fallback_level', 0,
      'layer',         'overall'
    ),
    'metrics', v_overall_metrics,
    'grade', v_overall_grade,
    'has_inspections',  v_has_insp,
    'severity_measured', v_overall_measured,
    'memory_care_peer_set', case
      when v_mc_n > 0 then jsonb_build_object(
        'definition', coalesce(v_fac.state_code, '?') || ' / ' || v_bucket || ' beds / memory-care',
        'n', v_mc_n,
        'fallback_level', 0,
        'layer', 'memory-care'
      )
      else null
    end,
    'memory_care_metrics', v_mc_metrics,
    'memory_care_severity_measured', case when v_mc_n > 0 then to_jsonb(v_mc_measured) else null end,
    'trajectory_series', coalesce(v_traj_json, '[]'::jsonb),
    'heatmap',           coalesce(v_heat_json, '[]'::jsonb),
    'pull_quote',        v_quote_json
  );
end;
$function$;

comment on function public.facility_snapshot(uuid) is
  'Quality snapshot for a facility page. Severity percentile is null when half or more of the peer group''s findings in 36 months have no severity, no class, and no immediate-jeopardy flag. The letter grade stays null in that case. severity_measured is false then. Frequency stays null when there is no routine inspection. Trajectory still counts findings. Header rows (one letter and 0000), C0010, and M9999 are left out of the 36-month metrics and the uncoded share. A null or blank code still counts.';

comment on function public.facility_snapshot(uuid) is
  'Quality snapshot with two peer layers in the same state and bed-size group. peer_set is every publishable home. memory_care_peer_set is present only when this home has serves_memory_care true, and its medians use only those homes. Null serves_memory_care counts as false. Header rows, the narrow tie rule, and the 36-month window match 0088. Not applied until Blake runs this migration.';
