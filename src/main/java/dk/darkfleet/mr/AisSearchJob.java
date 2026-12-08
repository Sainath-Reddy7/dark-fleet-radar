package dk.darkfleet.mr;

import java.io.IOException;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;

/**
 * Unit 1 "Searching" checkbox: a distributed search job over the whole AIS
 * archive for every ping of a suspect vessel (MMSI). Running this on a single
 * machine would scan every file sequentially; MapReduce fans it out across the
 * cluster - which is exactly the "why big data?" story from the handout.
 *
 * usage: hadoop jar ... dk.darkfleet.mr.AisSearchJob <input> <output> <mmsi>
 */
public final class AisSearchJob {

    public static final class SearchMapper extends Mapper<LongWritable, Text, Text, Text> {
        private String needle;
        private final Text hit = new Text();

        @Override protected void setup(Context ctx) {
            needle = ctx.getConfiguration().get("darkfleet.search.mmsi");
        }

        @Override protected void map(LongWritable lineno, Text line, Context ctx)
                throws IOException, InterruptedException {
            String raw = line.toString();
            String delim = raw.indexOf(';') >= 0 ? ";" : ",";
            String[] f = raw.split(delim);
            if (f.length > 2) {
                String mmsi = f[2].trim().replaceAll("\\D", "");
                if (mmsi.equals(needle)) {
                    hit.set(raw);
                    ctx.write(new Text(mmsi), hit);
                }
            }
        }
    }

    public static final class SearchReducer extends Reducer<Text, Text, Text, Text> {
        @Override protected void reduce(Text mmsi, Iterable<Text> rows, Context ctx)
                throws IOException, InterruptedException {
            for (Text r : rows) ctx.write(mmsi, r);
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) {
            System.err.println("usage: AisSearchJob <input path> <output path> <mmsi>");
            System.exit(2);
        }
        Configuration conf = new Configuration();
        conf.set("darkfleet.search.mmsi", args[2]);
        Job job = Job.getInstance(conf, "darkfleet-ais-search-" + args[2]);
        job.setJarByClass(AisSearchJob.class);
        job.setMapperClass(SearchMapper.class);
        job.setReducerClass(SearchReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        FileOutputFormat.setOutputPath(job, new Path(args[1]));
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}
