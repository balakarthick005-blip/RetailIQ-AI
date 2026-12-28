import java.sql.*;
import java.io.*;

public class OracleTest {
    public static void main(String[] args) throws Exception {

        Class.forName("oracle.jdbc.driver.OracleDriver");

        String url = "jdbc:oracle:thin:@127.0.0.1:1521:orcl";
        String username = "RETAILIQ";

        BufferedReader reader = new BufferedReader(
            new InputStreamReader(System.in)
        );

        String password = reader.readLine();

        Connection conn = DriverManager.getConnection(
            url, username, password
        );

        System.out.println("Oracle connection successful!");

        Statement stmt = conn.createStatement();

        ResultSet rs = stmt.executeQuery(
            "SELECT COUNT(*) FROM sales"
        );

        if (rs.next()) {
            System.out.println("Total sales records: " + rs.getInt(1));
        }

        rs.close();
        stmt.close();
        conn.close();
    }
}