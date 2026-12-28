import java.sql.*;
import java.io.*;

/* Compatible with legacy Java syntax. Reads password from UTF-8 stdin only. */
public class OracleExport {
    static String quote(String s) throws IOException {
        if (s == null) throw new IOException("Unexpected NULL in export");
        StringBuffer b = new StringBuffer();
        b.append('"');
        for (int i=0; i<s.length(); i++) {
            char c=s.charAt(i);
            if (c=='"') b.append('"');
            b.append(c);
        }
        b.append('"');
        return b.toString();
    }
    static void export(Connection conn, File dir, String file, String header, String sql)
            throws Exception {
        Statement stmt=conn.createStatement();
        try {
            ResultSet rs=stmt.executeQuery(sql);
            try {
                BufferedWriter w=new BufferedWriter(new OutputStreamWriter(
                    new FileOutputStream(new File(dir,file)),"UTF-8"));
                try {
                    w.write(header); w.newLine();
                    int n=rs.getMetaData().getColumnCount(), count=0;
                    while(rs.next()) {
                        for(int j=1;j<=n;j++) {
                            if(j>1) w.write(",");
                            w.write(quote(rs.getString(j)));
                        }
                        w.newLine(); count++;
                    }
                    if(count==0) throw new IOException("Empty export: "+file);
                    System.out.println(file+": "+count+" rows");
                } finally { w.close(); }
            } finally { rs.close(); }
        } finally { stmt.close(); }
    }
    public static void main(String[] args) throws Exception {
        if(args.length!=1) throw new IllegalArgumentException("Supply staging directory");
        File dir=new File(args[0]);
        if(!dir.isDirectory()) throw new IOException("Staging directory missing");
        BufferedReader reader=new BufferedReader(new InputStreamReader(System.in,"UTF-8"));
        String password=reader.readLine();
        if(password==null || password.length()==0) throw new IOException("Password required");
        Class.forName("oracle.jdbc.driver.OracleDriver");
        Connection conn=DriverManager.getConnection(
            "jdbc:oracle:thin:@127.0.0.1:1521:orcl","RETAILIQ",password);
        try {
            conn.setAutoCommit(false);
            Statement session=conn.createStatement();
            try {
                session.execute("ALTER SESSION SET NLS_NUMERIC_CHARACTERS = '.,'");
                session.execute("SET TRANSACTION READ ONLY");
            } finally { session.close(); }
            export(conn,dir,"products.csv",
                "product_id,product_name,category,pack_size,supplier_id,cost_price,selling_price,reorder_level",
                "SELECT product_id,product_name,category,pack_size,supplier_id,TO_CHAR(cost_price,'FM99999990D00'),TO_CHAR(selling_price,'FM99999990D00'),TO_CHAR(reorder_level,'FM9999999990') FROM products ORDER BY product_id");
            export(conn,dir,"sales.csv",
                "sale_id,bill_id,sale_date,sale_time,product_id,quantity,unit_price,discount_amount,total_amount,payment_method",
                "SELECT sale_id,bill_id,TO_CHAR(sale_date,'YYYY-MM-DD'),sale_time,product_id,TO_CHAR(quantity,'FM9999999990'),TO_CHAR(unit_price,'FM99999990D00'),TO_CHAR(discount_amount,'FM99999990D00'),TO_CHAR(total_amount,'FM9999999990D00'),payment_method FROM sales ORDER BY sale_id");
            export(conn,dir,"inventory.csv",
                "inventory_id,product_id,snapshot_date,opening_stock,stock_received,stock_sold,current_stock,reorder_level",
                "SELECT inventory_id,product_id,TO_CHAR(snapshot_date,'YYYY-MM-DD'),TO_CHAR(opening_stock,'FM9999999990'),TO_CHAR(stock_received,'FM9999999990'),TO_CHAR(stock_sold,'FM9999999990'),TO_CHAR(current_stock,'FM9999999990'),TO_CHAR(reorder_level,'FM9999999990') FROM inventory ORDER BY inventory_id");
            conn.rollback();
        } finally { conn.close(); }
    }
}
