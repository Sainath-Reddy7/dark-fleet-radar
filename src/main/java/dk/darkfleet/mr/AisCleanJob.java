package dk.darkfleet.mr;

import java.io.DataInput;
import java.io.DataOutput;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.io.WritableComparable;
import org.apache.hadoop.io.WritableComparator;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Partitioner;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;

/**
 * Unit 1 centerpiece: classic Hadoop MapReduce cleaning job for raw DMA AIS CSV.
 *
 * Input : raw daily CSV (Danish locale: ';' or ',' delimiter, decimal commas,
 *         timestamp dd/MM/yyyy HH:mm:ss, 26 columns).
 * Output: canonical clean CSV "mmsi,epoch_seconds,lat,lon,sog" - one line per
 *         position report, sorted by timestamp WITHIN each vessel.
 *
 * Syllabus mapping (Unit 1):
 *   Mapper       - parse/validate each ping, drop malformed lines (counted)
 *   Combiner     - collapse duplicate (mmsi,timestamp) reports; the same ping is
 *                  often received by several coastal base stations, so this
 *                  genuinely cuts shuffle volume map-side
 *   Partitioner   - custom hash partitioner on MMSI only, so every ping of a
 *                  vessel reaches the same reducer even with secondary sort
 *   Sorting       - secondary sort: composite key (mmsi, ts); grouping
 *                  comparator groups by mmsi so the reducer sees each vessel's
 *                  pings in time order
 *   Reducer      - dedup + emit canonical clean rows
 *
 * Run (inside the course Docker cluster):
 *   hadoop jar target/scala-2.12/*.jar dk.darkfleet.mr.AisCleanJob /darkfleet/raw-extracted /darkfleet/clean
 */
public final class AisCleanJob {

    /** Composite key: (mmsi, epoch seconds) -> secondary sort by time per vessel. */
    public static final class MmsiTsKey implements WritableComparable<MmsiTsKey> {
        private long mmsi;
        private long ts;

        public void set(long mmsi, long ts) { this.mmsi = mmsi; this.ts = ts; }
        public long getMmsi() { return mmsi; }
        public long getTs() { return ts; }

        @Override public void write(DataOutput out) throws IOException {
            out.writeLong(mmsi); out.writeLong(ts);
        }
        @Override public void readFields(DataInput in) throws IOException {
            mmsi = in.readLong(); ts = in.readLong();
        }
        @Override public int compareTo(MmsiTsKey o) {
            int c = Long.compare(mmsi, o.mmsi);
            return c != 0 ? c : Long.compare(ts, o.ts);
        }
        @Override public boolean equals(Object o) {
            return o instanceof MmsiTsKey && compareTo((MmsiTsKey) o) == 0;
        }
        @Override public int hashCode() { return (int) (mmsi ^ (mmsi >>> 32)); }
    }

    /** Group all pings of one vessel into one reduce() call (secondary sort). */
    public static final class MmsiGroupingComparator extends WritableComparator {
        public MmsiGroupingComparator() { super(MmsiTsKey.class, true); }
        @Override public int compare(byte[] b1, int s1, int l1, byte[] b2, int s2, int l2) {
            // first 8 bytes of the serialized key are the mmsi (a long)
            long m1 = readLong(b1, s1), m2 = readLong(b2, s2);
            return Long.compare(m1, m2);
        }
    }

    /** Partition by vessel id only - all pings of a vessel to one reducer. */
    public static final class VesselPartitioner extends Partitioner<MmsiTsKey, Text> {
        @Override public int getPartition(MmsiTsKey key, Text value, int numPartitions) {
            return (int) Math.floorMod(key.getMmsi(), numPartitions);
        }
    }

    public static enum CleanCounters { MALFORMED_LINES, VALID_PINGS, DUPLICATE_PINGS }

    public static final class AisCleanMapper extends Mapper<LongWritable, Text, MmsiTsKey, Text> {
        private final MmsiTsKey keyOut = new MmsiTsKey();
        private final Text valOut = new Text();
        private final SimpleDateFormat dmaFormat =
                new SimpleDateFormat("dd/MM/yyyy HH:mm:ss", Locale.US);

        @Override protected void map(LongWritable lineno, Text line, Context ctx)
                throws IOException, InterruptedException {
            String raw = line.toString();
            String delim = raw.indexOf(';') >= 0 ? ";" : ",";
            String[] f = raw.split(delim);
            if (f.length < 9) { ctx.getCounter(CleanCounters.MALFORMED_LINES).increment(1); return; }
            try {
                Date d = dmaFormat.parse(f[0].trim());
                long mmsi = Long.parseLong(f[2].trim().replaceAll("\\D", ""));
                double lat = Double.parseDouble(f[3].trim().replace(',', '.'));
                double lon = Double.parseDouble(f[4].trim().replace(',', '.'));
                double sog = f[7].trim().isEmpty() ? Double.NaN
                        : Double.parseDouble(f[7].trim().replace(',', '.'));
                if (d == null || mmsi <= 0 || lat < -90 || lat > 90 || lon < -180 || lon > 180)
                    throw new IllegalArgumentException("out of range");
                long ts = d.getTime() / 1000L;
                keyOut.set(mmsi, ts);
                valOut.set(lat + "," + lon + "," + (Double.isNaN(sog) ? "" : sog));
                ctx.write(keyOut, valOut);
                ctx.getCounter(CleanCounters.VALID_PINGS).increment(1);
            } catch (Exception e) {
                ctx.getCounter(CleanCounters.MALFORMED_LINES).increment(1);
            }
        }
    }

    /** Map-side dedup of identical (mmsi, ts) reports from overlapping base stations. */
    public static final class DedupCombiner extends Reducer<MmsiTsKey, Text, MmsiTsKey, Text> {
        private boolean seen = false; // per key group (combiner groups by key)
        @Override protected void reduce(MmsiTsKey key, Iterable<Text> vals, Context ctx)
                throws IOException, InterruptedException {
            for (Text v : vals) {
                if (seen) { ctx.getCounter(CleanCounters.DUPLICATE_PINGS).increment(1); continue; }
                ctx.write(key, v);
                seen = true;
            }
            seen = false;
        }
    }

    public static final class CleanReducer extends Reducer<MmsiTsKey, Text, MmsiTsKey, Text> {
        private final Text out = new Text();
        private long lastTs = Long.MIN_VALUE;
        @Override protected void reduce(MmsiTsKey key, Iterable<Text> vals, Context ctx)
                throws IOException, InterruptedException {
            for (Text v : vals) {
                if (key.getTs() == lastTs) { continue; } // dedup (combiner not guaranteed)
                lastTs = key.getTs();
                out.set(key.getMmsi() + "," + key.getTs() + "," + v.toString());
                ctx.write(key, out);
            }
            lastTs = Long.MIN_VALUE;
        }
        // NOTE: key written is the composite; use only the value line for downstream
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            System.err.println("usage: AisCleanJob <input path> <output path>");
            System.exit(2);
        }
        Configuration conf = new Configuration();
        Job job = Job.getInstance(conf, "darkfleet-ais-clean");
        job.setJarByClass(AisCleanJob.class);

        job.setMapperClass(AisCleanMapper.class);
        job.setCombinerClass(DedupCombiner.class);
        job.setReducerClass(CleanReducer.class);
        job.setPartitionerClass(VesselPartitioner.class);
        // secondary sort: natural ordering of MmsiTsKey (mmsi, then ts) sorts the keys;
        // the grouping comparator below makes one reduce() call per vessel
        job.setGroupingComparatorClass(MmsiGroupingComparator.class);

        job.setMapOutputKeyClass(MmsiTsKey.class);
        job.setMapOutputValueClass(Text.class);
        job.setOutputKeyClass(MmsiTsKey.class);
        job.setOutputValueClass(Text.class);

        // compression demo (Unit 1: record vs block) - enable via -D on CLI if wanted
        // conf.setBoolean("mapreduce.output.fileoutputformat.compress", true);

        FileInputFormat.addInputPath(job, new Path(args[0]));
        FileOutputFormat.setOutputPath(job, new Path(args[1]));
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}
