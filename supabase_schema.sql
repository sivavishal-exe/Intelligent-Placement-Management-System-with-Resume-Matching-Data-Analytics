-- Run this SQL in your Supabase Dashboard -> SQL Editor to create ResumeIQ tables

CREATE TABLE IF NOT EXISTS public.users (
    id BIGSERIAL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('student', 'admin')),
    password_hash TEXT NOT NULL,
    department TEXT NOT NULL DEFAULT 'CSE',
    cgpa DOUBLE PRECISION NOT NULL DEFAULT 7.5,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.drives (
    id BIGSERIAL PRIMARY KEY,
    company TEXT NOT NULL,
    role TEXT NOT NULL,
    package_lpa DOUBLE PRECISION NOT NULL DEFAULT 6.0,
    min_cgpa DOUBLE PRECISION NOT NULL DEFAULT 6.5,
    max_backlogs INTEGER NOT NULL DEFAULT 0,
    department_eligibility TEXT NOT NULL DEFAULT 'All',
    deadline TEXT NOT NULL DEFAULT '2027-03-31',
    jd_text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Closed')),
    created_by TEXT NOT NULL DEFAULT 'system',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.students (
    id BIGSERIAL PRIMARY KEY,
    roll_no TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    email TEXT NOT NULL DEFAULT '',
    department TEXT NOT NULL DEFAULT 'CSE',
    cgpa DOUBLE PRECISION NOT NULL,
    backlogs INTEGER NOT NULL DEFAULT 0,
    skills_count INTEGER NOT NULL DEFAULT 6,
    certifications INTEGER NOT NULL DEFAULT 1,
    projects INTEGER NOT NULL DEFAULT 2,
    internships INTEGER NOT NULL DEFAULT 0,
    placed INTEGER NOT NULL DEFAULT 0 CHECK (placed IN (0, 1)),
    placed_company TEXT NOT NULL DEFAULT '',
    package_lpa DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.applications (
    id BIGSERIAL PRIMARY KEY,
    drive_id BIGINT NOT NULL REFERENCES public.drives(id) ON DELETE CASCADE,
    candidate_name TEXT NOT NULL,
    filename TEXT NOT NULL,
    match_score DOUBLE PRECISION NOT NULL,
    ats_score DOUBLE PRECISION NOT NULL,
    skill_score DOUBLE PRECISION NOT NULL,
    sim DOUBLE PRECISION NOT NULL,
    matched_skills TEXT NOT NULL DEFAULT '',
    missing_skills TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Applied'
        CHECK (status IN ('Applied', 'Shortlisted', 'Interview', 'Selected', 'Rejected')),
    screened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enable Row Level Security (service/secret key bypasses RLS on the Python server)
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.drives ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.students ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.applications ENABLE ROW LEVEL SECURITY;
