-- Drop the table if it exists to ensure a clean slate, or just create if not exists
CREATE TABLE IF NOT EXISTS public.slots (
  slot_time TIMESTAMP WITHOUT TIME ZONE PRIMARY KEY,
  is_booked BOOLEAN DEFAULT FALSE NOT NULL
);

-- Enable Row Level Security (RLS) on the table
ALTER TABLE public.slots ENABLE ROW LEVEL SECURITY;

-- Allow anonymous users to perform all CRUD operations on the slots table
-- (This is necessary since we are using the Anon Key from the backend for simplicity)
CREATE POLICY "Enable ALL for Anonymous Users" 
ON public.slots
FOR ALL
TO anon
USING (true)
WITH CHECK (true);
