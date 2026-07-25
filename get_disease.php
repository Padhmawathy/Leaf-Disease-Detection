<?php

$conn =  new mysqli("localhost","esskay012024_prasath","Solutions@12345.","esskay012024_data");

if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

$sql = "SELECT disease_name FROM plant_disease ORDER BY id DESC LIMIT 1";
$result = $conn->query($sql);

if ($row = $result->fetch_assoc()) {
    echo $row['disease_name'];
} else {
    echo "No Data";
}

$conn->close();

?>